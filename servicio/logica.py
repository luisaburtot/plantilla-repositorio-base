"""Funcionalidad del analista de alertas, sin nada de HTTP.

Lee las alertas que el detector de intrusos escribió, entrega cada una al
agente junto con el procedimiento de su firma y lleva la decisión de bloqueo
de su dirección de origen. El análisis lo hace el agente de agente.py, con
Gemini; aquí no hay un análisis de reemplazo.

Hay dos modos de decisión, que se eligen con la variable de entorno
MODO_DECISION:
  - supervisado (por defecto): todo bloqueo espera a que una persona lo
    apruebe o lo rechace;
  - automatico: el agente aprueba por sí mismo los bloqueos que el
    procedimiento autoriza, y los demás esperan a una persona.

Los archivos se leen cuando se necesitan, no al importar el módulo, así el
servicio arranca aunque falte alguno. Del archivo de alertas, que crece
mientras el detector trabaja, cada lectura toma solo lo que se agregó desde
la anterior.
"""
import ipaddress
import json
import logging
import os
import threading
import time
from datetime import datetime, timedelta, timezone

from langgraph.types import Command

from servicio import agente, config

logger = logging.getLogger("servicio")

# Carpeta con un procedimiento por firma.
CARPETA_PROCEDIMIENTOS = "datos/procedimientos"

# Ruta de triaje según la severidad de la firma (1 es la más alta). Una
# severidad que no está aquí se trata como la más baja.
RUTAS = {1: "urgente", 2: "normal"}

# Segundos entre dos revisiones del vigilante, segundos que espera cuando
# el análisis de una alerta falla y veces que lo intenta antes de dejarla.
SEGUNDOS_ENTRE_REVISIONES = 3
SEGUNDOS_TRAS_ERROR = 60
INTENTOS_POR_ALERTA = 3

# Segundos que el vigilante deja pasar antes de analizar otra alerta con la
# misma firma y el mismo origen que una ya analizada.
SEGUNDOS_ENTRE_IGUALES = 60

# Lo leído del archivo de alertas: qué archivo es, hasta qué posición se
# leyó y las alertas encontradas.
LECTURA = {"ruta": "", "posicion": 0, "alertas": []}

# Solo una lectura del archivo de alertas a la vez.
CANDADO_LECTURA = threading.Lock()

# Ejecución del agente de cada alerta ya analizada, por identificador de
# alerta, y momento en que se analizó. Viven en memoria.
HILOS = {}
MOMENTOS = {}

# Cuenta las ejecuciones, para dar a cada una un thread_id distinto.
EJECUCIONES = 0

# Solo una ejecución del agente a la vez.
CANDADO = threading.Lock()


def modo_actual():
    """Devuelve el modo de decisión; si no se pide otro, supervisado."""
    return config.modo_decision()


def es_direccion(texto):
    """Dice si un texto es una dirección IP bien formada."""
    try:
        ipaddress.ip_address(texto)
    except ValueError:
        return False
    return True


def leer_alerta(linea):
    """Devuelve los datos de la alerta de una línea, o None si no es una."""
    # Una línea que no es JSON válido no es una alerta.
    try:
        evento = json.loads(linea)
    except ValueError:
        return None
    # Suricata escribe varios tipos de evento; interesan las alertas.
    if not isinstance(evento, dict) or evento.get("event_type") != "alert":
        return None
    # Una alerta sin sus campos, o con una dirección mal formada, se
    # descarta.
    try:
        alerta = {
            "firma": int(evento["alert"]["signature_id"]),
            "nombre": str(evento["alert"]["signature"]),
            "fecha": str(evento["timestamp"]),
            "severidad": int(evento["alert"]["severity"]),
            "origen": str(evento["src_ip"]),
            "destino": str(evento["dest_ip"]),
        }
    except (KeyError, TypeError, ValueError):
        return None
    if not es_direccion(alerta["origen"]):
        return None
    if not es_direccion(alerta["destino"]):
        return None
    alerta["ruta"] = RUTAS.get(alerta["severidad"], "baja")
    return alerta


def listar_alertas():
    """Devuelve las alertas del archivo, con su id y su ruta de triaje."""
    ruta = config.ruta_alertas()
    if not os.path.exists(ruta):
        return []
    with CANDADO_LECTURA:
        # Si el archivo es otro, o es más corto que lo ya leído, se lee
        # desde el principio.
        if (
            LECTURA["ruta"] != ruta
            or os.path.getsize(ruta) < LECTURA["posicion"]
        ):
            LECTURA.update(ruta=ruta, posicion=0, alertas=[])
        with open(ruta, "rb") as archivo:
            archivo.seek(LECTURA["posicion"])
            for linea in archivo:
                # Una línea a medio escribir se lee la próxima vez.
                if not linea.endswith(b"\n"):
                    break
                LECTURA["posicion"] += len(linea)
                alerta = leer_alerta(linea)
                if alerta is not None:
                    # El id sale del orden de llegada: A-001, A-002...
                    numero = len(LECTURA["alertas"]) + 1
                    alerta["id"] = f"A-{numero:03d}"
                    LECTURA["alertas"].append(alerta)
        # Se entrega una copia de cada alerta.
        return [dict(alerta) for alerta in LECTURA["alertas"]]


def buscar_alerta(alerta_id):
    """Devuelve la alerta con ese id, o None si no existe."""
    for alerta in listar_alertas():
        if alerta["id"] == alerta_id:
            return alerta
    return None


def cargar_procedimientos():
    """Lee los procedimientos y los devuelve por número de firma.

    De cada archivo se toman tres líneas, "Firma:", "Acción:" y "Bloqueo
    automático:", y su texto completo, que es lo que lee el modelo.
    """
    procedimientos = {}
    if not os.path.isdir(CARPETA_PROCEDIMIENTOS):
        return procedimientos
    for nombre in sorted(os.listdir(CARPETA_PROCEDIMIENTOS)):
        if not nombre.endswith(".md"):
            continue
        firma = None
        datos = {"archivo": nombre, "accion": "escalar", "automatico": False}
        ruta = os.path.join(CARPETA_PROCEDIMIENTOS, nombre)
        with open(ruta, encoding="utf-8") as archivo:
            datos["texto"] = archivo.read()
        for linea in datos["texto"].splitlines():
            # Lo que sigue a los dos puntos es el valor.
            valor = linea.partition(":")[2].strip()
            if linea.startswith("Firma:"):
                firma = int(valor)
            elif linea.startswith("Acción:"):
                datos["accion"] = valor
            elif linea.startswith("Bloqueo automático:"):
                datos["automatico"] = valor.lower() == "sí"
        if firma is not None:
            procedimientos[firma] = datos
    return procedimientos


def estado_de(alerta_id):
    """Devuelve lo que el agente lleva hecho con una alerta, o None."""
    hilo = HILOS.get(alerta_id)
    if hilo is None:
        return None
    return agente.agente.get_state(hilo).values


def analizar(alerta_id):
    """Entrega una alerta al agente y devuelve su análisis.

    Devuelve None si la alerta no existe. Una alerta ya analizada conserva
    su análisis y su bloqueo. Si Gemini no responde, deja pasar la
    excepción del agente.
    """
    global EJECUCIONES
    alerta = buscar_alerta(alerta_id)
    if alerta is None:
        return None
    with CANDADO:
        if alerta_id not in HILOS:
            procedimiento = cargar_procedimientos().get(alerta["firma"], {})
            EJECUCIONES += 1
            hilo = {
                "configurable": {"thread_id": f"{alerta_id}-{EJECUCIONES}"}
            }
            # El agente corre hasta terminar, o hasta detenerse a esperar
            # la decisión de una persona.
            agente.agente.invoke(
                {
                    "alerta": alerta,
                    "procedimiento": procedimiento,
                    "modo": modo_actual(),
                },
                hilo,
            )
            HILOS[alerta_id] = hilo
            MOMENTOS[alerta_id] = time.time()
            logger.info(
                "alerta %s analizada, firma %s", alerta_id, alerta["firma"]
            )
        return estado_de(alerta_id)["analisis"]


def consultar_bloqueo(alerta_id):
    """Devuelve el bloqueo de una alerta, o None si no tiene ninguno."""
    estado = estado_de(alerta_id)
    if estado is None or not estado["bloqueo"]:
        return None
    return estado["bloqueo"]


def decidir(alerta_id, decision):
    """Entrega al agente la decisión de una persona sobre un bloqueo.

    Devuelve el bloqueo como queda, o None si la alerta no tiene ninguno.
    """
    with CANDADO:
        bloqueo = consultar_bloqueo(alerta_id)
        if bloqueo is None:
            return None
        # Solo cambia un bloqueo pendiente, y solo con una decisión conocida.
        if bloqueo["estado"] != "pendiente" or decision not in agente.ESTADOS:
            return bloqueo
        # El agente sigue desde el punto donde se detuvo.
        agente.agente.invoke(Command(resume=decision), HILOS[alerta_id])
        bloqueo = consultar_bloqueo(alerta_id)
        logger.info(
            "bloqueo de %s %s por una persona", alerta_id, bloqueo["estado"]
        )
        return bloqueo


def alertas_con_estado():
    """Devuelve las alertas, cada una con su análisis y su bloqueo."""
    alertas = listar_alertas()
    for alerta in alertas:
        estado = estado_de(alerta["id"])
        alerta["analisis"] = estado["analisis"] if estado else None
        alerta["bloqueo"] = (estado["bloqueo"] or None) if estado else None
    return alertas


def reiniciar():
    """Olvida los análisis y los bloqueos hechos hasta ahora."""
    HILOS.clear()
    MOMENTOS.clear()


def bloqueo_en_curso(bloqueo):
    """Dice si un bloqueo está pendiente o aprobado y todavía vigente."""
    if bloqueo is None:
        return False
    if bloqueo["estado"] == "pendiente":
        return True
    if bloqueo["estado"] == "aprobado":
        vence = datetime.fromisoformat(bloqueo["fecha"]) + timedelta(
            seconds=bloqueo["vence_en"]
        )
        return datetime.now(timezone.utc) < vence
    return False


def ya_atendida(alerta):
    """Dice si hay una alerta igual que el agente acaba de atender.

    Dos alertas son iguales si tienen la misma firma y el mismo origen. La
    anterior cuenta mientras su bloqueo esté pendiente o vigente, y también
    durante los segundos que siguen a su análisis.
    """
    for alerta_id in list(HILOS):
        estado = estado_de(alerta_id)
        anterior = estado["alerta"]
        if anterior["firma"] != alerta["firma"]:
            continue
        if anterior["origen"] != alerta["origen"]:
            continue
        if bloqueo_en_curso(estado["bloqueo"] or None):
            return True
        if time.time() - MOMENTOS[alerta_id] < SEGUNDOS_ENTRE_IGUALES:
            return True
    return False


def vigilar():
    """Analiza por su cuenta las alertas que llegan con el servicio en marcha.

    Revisa el archivo de alertas cada pocos segundos y entrega al agente,
    de a una, las alertas nuevas. No entrega una alerta igual a otra que el
    agente acaba de atender.
    """
    # Las alertas que ya estaban al arrancar no se analizan solas.
    atendidas = len(listar_alertas())
    fallos = 0
    logger.info("vigilante en marcha, %s alertas anteriores", atendidas)
    while True:
        time.sleep(SEGUNDOS_ENTRE_REVISIONES)
        try:
            alertas = listar_alertas()
            if len(alertas) <= atendidas:
                continue
            alerta = alertas[atendidas]
            if not ya_atendida(alerta):
                analizar(alerta["id"])
        except Exception as error:
            # Un fallo no detiene al vigilante. La alerta se intenta de
            # nuevo más tarde, hasta agotar los intentos.
            fallos += 1
            logger.warning(
                "vigilante: fallo %s de %s con la alerta %s (%s)",
                fallos,
                INTENTOS_POR_ALERTA,
                f"A-{atendidas + 1:03d}",
                type(error).__name__,
            )
            if fallos < INTENTOS_POR_ALERTA:
                time.sleep(SEGUNDOS_TRAS_ERROR)
                continue
        atendidas += 1
        fallos = 0

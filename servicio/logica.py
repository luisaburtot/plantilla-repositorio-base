"""Funcionalidad del analista de alertas, sin nada de HTTP.

Lee las alertas que el detector de intrusos escribió, entrega cada una al
agente junto con el procedimiento de su firma y lleva la decisión de bloqueo
de su dirección de origen. El análisis lo hace el agente de agente.py, que
usa la cadena de cadena.py para consultar a Gemini; aquí no hay un análisis
de reemplazo.

Hay dos modos de decisión:
  - supervisado (por defecto): todo bloqueo espera a que una persona lo
    apruebe o lo rechace;
  - automatico: el agente aprueba por sí mismo los bloqueos que el
    procedimiento autoriza, y los demás esperan a una persona.
El servicio arranca en el modo de la variable de entorno MODO_DECISION. Una
persona puede cambiarlo con el servicio en marcha: el cambio vale para las
alertas que se analicen después y se pierde al reiniciar. Al pasar a
automático, el agente retoma además los bloqueos que estaban pendientes y
que su procedimiento autoriza.

Aparte del análisis, el agente explica cada alerta con la documentación de
Suricata ya descargada. Las decisiones de bloqueo y los cambios de modo
quedan escritos en dos archivos, y de ahí sale el registro de respuestas.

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

from servicio import agente, cadena, config

logger = logging.getLogger("servicio")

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

# Modo de decisión que eligió una persona con el servicio en marcha, y
# cuándo. Sin elección, el modo es el de la configuración.
MODO = {"modo": None, "fecha": ""}

# Solo un cambio de modo a la vez.
CANDADO_MODO = threading.Lock()

# Modos de decisión que existen.
MODOS = ("supervisado", "automatico")

# Explicación de cada alerta ya explicada, por identificador de alerta, y
# alertas que el servicio ya intentó explicar por su cuenta.
EXPLICACIONES = {}
INTENTADAS = set()

# Solo una explicación a la vez.
CANDADO_EXPLICACION = threading.Lock()

# Máximo de respuestas que entrega el registro.
MAXIMO_RESPUESTAS = 50

# Alertas que el vigilante no analizó por ser iguales a otra que el agente
# ya había atendido: el id de cada una con el id de esa otra.
OMITIDAS = {}


def modo_actual():
    """Devuelve el modo de decisión vigente.

    Es el que eligió una persona con el servicio en marcha. Si nadie lo
    cambió, es el de la configuración.
    """
    return MODO["modo"] or config.modo_decision()


def estado_del_modo():
    """Devuelve el modo vigente, quién lo fijó y cuándo."""
    if MODO["modo"] is None:
        return {
            "modo": config.modo_decision(),
            "decidido_por": "configuracion",
            "fecha": "",
        }
    return {
        "modo": MODO["modo"],
        "decidido_por": "persona",
        "fecha": MODO["fecha"],
    }


def ruta_modos():
    """Archivo con una línea por cada cambio de modo.

    Queda en la misma carpeta que el registro de decisiones.
    """
    carpeta = os.path.dirname(config.ruta_decisiones())
    return os.path.join(carpeta, "modos.jsonl")


def cambiar_modo(modo):
    """Cambia el modo de decisión por pedido de una persona.

    Devuelve el modo como queda. Si el modo pedido es el vigente, no
    cambia ni anota nada. Al pasar a automático, el agente retoma los
    bloqueos pendientes que su procedimiento autoriza.
    """
    with CANDADO_MODO:
        anterior = modo_actual()
        cambia = modo in MODOS and modo != anterior
        if cambia:
            MODO.update(modo=modo, fecha=agente.ahora())
            cambio = {
                "modo": modo,
                "anterior": anterior,
                "decidido_por": "persona",
                "fecha": MODO["fecha"],
            }
            ruta = ruta_modos()
            carpeta = os.path.dirname(ruta)
            if carpeta:
                os.makedirs(carpeta, exist_ok=True)
            with open(ruta, "a", encoding="utf-8") as archivo:
                archivo.write(json.dumps(cambio) + "\n")
            logger.info("modo cambiado a %s por una persona", modo)
        estado = estado_del_modo()
    if cambia and modo == "automatico":
        retomar_pendientes()
    return estado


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
    # Lo que escribió quien generó el tráfico, si la alerta es de HTTP. No
    # va al modelo ni a las respuestas del servicio: la cadena lo lee solo
    # para saber si trae una orden.
    http = evento.get("http")
    if not isinstance(http, dict):
        http = {}
    alerta["url"] = str(http.get("url", ""))
    alerta["agente_de_usuario"] = str(http.get("http_user_agent", ""))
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
            procedimiento = cadena.cargar_procedimientos().get(
                alerta["firma"], {}
            )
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


def retomar_pendientes():
    """Entrega al agente los bloqueos pendientes que puede aprobar solo.

    Se usa cuando el modo pasa a automático. El agente aprueba los
    bloqueos cuyo procedimiento autoriza el bloqueo sin esperar a una
    persona; los demás siguen pendientes. Devuelve los identificadores de
    las alertas cuyo bloqueo aprobó.
    """
    aprobados = []
    with CANDADO:
        for alerta_id in list(HILOS):
            # Si mientras tanto el modo volvió a supervisado, no sigue.
            if modo_actual() != "automatico":
                break
            estado = estado_de(alerta_id)
            bloqueo = estado["bloqueo"]
            if not bloqueo or bloqueo["estado"] != "pendiente":
                continue
            if not estado["procedimiento"].get("automatico"):
                continue
            # El agente sigue desde el punto donde se detuvo.
            agente.agente.invoke(
                Command(resume=agente.RETOMAR), HILOS[alerta_id]
            )
            aprobados.append(alerta_id)
            logger.info(
                "bloqueo de %s aprobado por el agente al pasar a automatico",
                alerta_id,
            )
    return aprobados


def alertas_con_estado():
    """Devuelve las alertas con su análisis, su bloqueo y su explicación.

    Una alerta que el vigilante no analizó, por ser igual a otra ya
    atendida, lleva el identificador de esa otra.
    """
    alertas = listar_alertas()
    for alerta in alertas:
        estado = estado_de(alerta["id"])
        alerta["analisis"] = estado["analisis"] if estado else None
        alerta["bloqueo"] = (estado["bloqueo"] or None) if estado else None
        alerta["explicacion"] = EXPLICACIONES.get(alerta["id"])
        alerta["igual_a"] = None if estado else OMITIDAS.get(alerta["id"])
    return alertas


def reiniciar():
    """Olvida los análisis, los bloqueos, las explicaciones y el modo
    elegido por una persona."""
    HILOS.clear()
    MOMENTOS.clear()
    EXPLICACIONES.clear()
    INTENTADAS.clear()
    OMITIDAS.clear()
    MODO.update(modo=None, fecha="")


def explicar(alerta_id):
    """Pide la explicación de una alerta con la documentación de Suricata.

    Devuelve None si la alerta no existe. Una alerta ya explicada conserva
    su explicación. Una explicación que no se mostró, porque traía datos
    sin respaldo, se pide otra vez. Si no hay documentación para su firma,
    o Gemini no responde, deja pasar la excepción de la cadena.
    """
    alerta = buscar_alerta(alerta_id)
    if alerta is None:
        return None
    with CANDADO_EXPLICACION:
        guardada = EXPLICACIONES.get(alerta_id)
        # La explicación que se muestra trae al menos una cita.
        if guardada is None or not guardada["documentacion"]:
            guardada = cadena.explicar(alerta)
            EXPLICACIONES[alerta_id] = guardada
            if guardada["documentacion"]:
                logger.info(
                    "alerta %s explicada, firma %s",
                    alerta_id,
                    alerta["firma"],
                )
        return guardada


def documentacion():
    """Devuelve qué documentación de Suricata hay descargada.

    Sin nada descargado, la versión y la fecha van vacías y las listas
    también.
    """
    indice = cadena.cargar_documentacion()
    textos = []
    for texto in indice.get("textos", []):
        if isinstance(texto, dict) and "archivo" in texto:
            textos.append(str(texto["archivo"]))
    firmas = []
    for firma in indice.get("firmas", {}):
        if str(firma).isdigit():
            firmas.append(int(firma))
    return {
        "version": str(indice.get("version", "")),
        "descargado": str(indice.get("descargado", "")),
        "textos": textos,
        "firmas": sorted(firmas),
    }


def leer_registro(ruta):
    """Devuelve las líneas de un registro, cada una como un diccionario.

    Un archivo que no existe da una lista vacía. Una línea que no es un
    objeto JSON se salta.
    """
    if not os.path.exists(ruta):
        return []
    lineas = []
    with open(ruta, encoding="utf-8") as archivo:
        for linea in archivo:
            try:
                dato = json.loads(linea)
            except ValueError:
                continue
            if isinstance(dato, dict):
                lineas.append(dato)
    return lineas


def respuestas():
    """Devuelve lo decidido, de lo más reciente a lo más antiguo.

    Junta las decisiones de bloqueo, del agente o de una persona, con los
    cambios de modo. Todas las respuestas tienen los mismos campos: los que
    no corresponden a su tipo van vacíos.
    """
    filas = []
    for cambio in leer_registro(ruta_modos()):
        filas.append(
            {
                "tipo": "modo",
                "fecha": str(cambio.get("fecha", "")),
                "decidido_por": str(cambio.get("decidido_por", "")),
                "alerta_id": "",
                "direccion": "",
                "estado": "",
                "vence_en": 0,
                "modo": str(cambio.get("modo", "")),
                "anterior": str(cambio.get("anterior", "")),
            }
        )
    for decision in leer_registro(config.ruta_decisiones()):
        filas.append(
            {
                "tipo": "bloqueo",
                "fecha": str(decision.get("fecha", "")),
                "decidido_por": str(decision.get("decidido_por", "")),
                "alerta_id": str(decision.get("alerta_id", "")),
                "direccion": str(decision.get("direccion", "")),
                "estado": str(decision.get("estado", "")),
                "vence_en": int(decision.get("vence_en") or 0),
                "modo": str(decision.get("modo", "")),
                "anterior": "",
            }
        )
    # Las fechas tienen todas el mismo formato: su orden de texto es el
    # orden en el tiempo. Entre dos de la misma fecha va primero la que se
    # anotó después. Si una es un cambio de modo y la otra un bloqueo, va
    # primero el bloqueo: al pasar a automático, el agente aprueba los
    # bloqueos pendientes después de anotar el cambio.
    filas.reverse()
    filas.sort(key=lambda fila: fila["fecha"], reverse=True)
    return filas[:MAXIMO_RESPUESTAS]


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


def igual_atendida(alerta):
    """Devuelve el id de una alerta igual que el agente acaba de atender.

    Dos alertas son iguales si tienen la misma firma y el mismo origen. La
    anterior cuenta mientras su bloqueo esté pendiente o vigente, y también
    durante los segundos que siguen a su análisis. Si no hay ninguna,
    devuelve None.
    """
    for alerta_id in list(HILOS):
        estado = estado_de(alerta_id)
        anterior = estado["alerta"]
        if anterior["firma"] != alerta["firma"]:
            continue
        if anterior["origen"] != alerta["origen"]:
            continue
        if bloqueo_en_curso(estado["bloqueo"] or None):
            return alerta_id
        if time.time() - MOMENTOS[alerta_id] < SEGUNDOS_ENTRE_IGUALES:
            return alerta_id
    return None


def atender(alerta):
    """Entrega al agente una alerta nueva.

    No entrega una alerta igual a otra que el agente acaba de atender:
    anota a cuál es igual.
    """
    igual = igual_atendida(alerta)
    if igual is None:
        analizar(alerta["id"])
    else:
        OMITIDAS[alerta["id"]] = igual


def vigilar():
    """Analiza por su cuenta las alertas que llegan con el servicio en marcha.

    Revisa el archivo de alertas cada pocos segundos y atiende, de a una,
    las alertas nuevas.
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
            atender(alertas[atendidas])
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


def explicar_pendiente():
    """Explica una alerta ya analizada que todavía no tiene explicación.

    Cada alerta se intenta una sola vez. Un fallo se anota y no se repite:
    la explicación se puede pedir después a mano.
    """
    for alerta_id in list(HILOS):
        if alerta_id in EXPLICACIONES or alerta_id in INTENTADAS:
            continue
        INTENTADAS.add(alerta_id)
        try:
            explicar(alerta_id)
        except cadena.SinDocumentacion:
            # Sin documentación para la firma no hay nada que explicar.
            pass
        except Exception as error:
            logger.warning(
                "explicador: fallo con la alerta %s (%s)",
                alerta_id,
                type(error).__name__,
            )
        # Una alerta por llamada.
        return


def explicador():
    """Explica por su cuenta las alertas que el agente ya analizó.

    Corre aparte del vigilante, para que una explicación no demore el
    análisis ni el bloqueo de la alerta siguiente.
    """
    while True:
        time.sleep(SEGUNDOS_ENTRE_REVISIONES)
        explicar_pendiente()

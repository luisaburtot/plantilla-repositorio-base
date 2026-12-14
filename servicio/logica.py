"""Funcionalidad del analista de alertas, sin nada de HTTP.

Lee las alertas que el detector de intrusos escribió, analiza cada una con
el procedimiento de su firma y lleva la decisión de bloqueo de su dirección
de origen. Aprobar un bloqueo aquí solo lo deja anotado: este módulo no
toca la red.

Hay dos modos de decisión, que se eligen con la variable de entorno
MODO_DECISION:
  - supervisado (por defecto): todo bloqueo espera a que una persona lo
    apruebe o lo rechace;
  - automatico: el servicio aprueba por sí mismo los bloqueos que el
    procedimiento autoriza, y los demás esperan a una persona.

Los archivos se leen cada vez que se necesitan, no al importar el módulo,
así el servicio arranca aunque falte alguno.
"""
import json
import os
from datetime import datetime, timezone

# Alertas en el formato de Suricata: un evento JSON por línea.
RUTA_ALERTAS = "datos/alertas_prueba/eve.json"

# Carpeta con un procedimiento por firma.
CARPETA_PROCEDIMIENTOS = "datos/procedimientos"

# Segundos que dura un bloqueo una vez aplicado.
SEGUNDOS_BLOQUEO = 60

# Ruta de triaje y gravedad según la severidad de la firma (1 es la más
# alta). Una severidad que no está aquí se trata como la más baja.
RUTAS = {1: "urgente", 2: "normal"}
GRAVEDADES = {1: "alta", 2: "media"}

# Estado en que queda un bloqueo según lo que decide la persona.
ESTADOS = {"aprobar": "aprobado", "rechazar": "rechazado"}

# Bloqueos propuestos, por identificador de alerta. Viven en memoria.
BLOQUEOS = {}


def modo_actual():
    """Devuelve el modo de decisión; si no se pide otro, supervisado."""
    if os.environ.get("MODO_DECISION") == "automatico":
        return "automatico"
    return "supervisado"


def ahora():
    """Devuelve la fecha y hora actual, en formato ISO."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def listar_alertas():
    """Devuelve las alertas del archivo, con su id y su ruta de triaje."""
    alertas = []
    if not os.path.exists(RUTA_ALERTAS):
        return alertas
    with open(RUTA_ALERTAS, encoding="utf-8") as archivo:
        for linea in archivo:
            # Una línea que no es JSON válido se salta.
            try:
                evento = json.loads(linea)
            except ValueError:
                continue
            # Suricata escribe varios tipos de evento; interesan las alertas.
            if evento.get("event_type") != "alert":
                continue
            severidad = evento["alert"]["severity"]
            alertas.append(
                {
                    # El id sale del orden de llegada: A-001, A-002...
                    "id": f"A-{len(alertas) + 1:03d}",
                    "firma": evento["alert"]["signature_id"],
                    "severidad": severidad,
                    "origen": evento["src_ip"],
                    "destino": evento["dest_ip"],
                    "ruta": RUTAS.get(severidad, "baja"),
                }
            )
    return alertas


def buscar_alerta(alerta_id):
    """Devuelve la alerta con ese id, o None si no existe."""
    for alerta in listar_alertas():
        if alerta["id"] == alerta_id:
            return alerta
    return None


def cargar_procedimientos():
    """Lee los procedimientos y los devuelve por número de firma.

    De cada archivo se toman tres líneas: "Firma:", "Acción:" y
    "Bloqueo automático:".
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
            for linea in archivo:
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


def proponer_bloqueo(alerta, automatico):
    """Anota el bloqueo de la dirección de origen de una alerta.

    Queda pendiente, salvo en modo automático cuando el procedimiento lo
    autoriza: ahí lo aprueba el propio servicio.
    """
    # Una alerta que ya tiene bloqueo conserva el que tiene.
    if alerta["id"] in BLOQUEOS:
        return
    bloqueo = {
        "alerta_id": alerta["id"],
        "direccion": alerta["origen"],
        "estado": "pendiente",
        "modo": modo_actual(),
        "decidido_por": "",
        "fecha": "",
        "vence_en": SEGUNDOS_BLOQUEO,
    }
    if bloqueo["modo"] == "automatico" and automatico:
        bloqueo["estado"] = "aprobado"
        bloqueo["decidido_por"] = "agente"
        bloqueo["fecha"] = ahora()
    BLOQUEOS[alerta["id"]] = bloqueo


def analizar(alerta_id):
    """Analiza una alerta con el procedimiento de su firma."""
    alerta = buscar_alerta(alerta_id)
    if alerta is None:
        # Respuesta provisional para una alerta que no existe.
        return {
            "gravedad": "sin informacion",
            "accion": "sin informacion",
            "resumen": "No encuentro esa alerta.",
            "fuentes": [],
        }
    gravedad = GRAVEDADES.get(alerta["severidad"], "baja")
    procedimiento = cargar_procedimientos().get(alerta["firma"])
    if procedimiento is None:
        # Sin procedimiento no se inventa una fuente: se escala.
        return {
            "gravedad": gravedad,
            "accion": "escalar",
            "resumen": (
                f"No encuentro un procedimiento para la firma "
                f"{alerta['firma']}: se escala a una persona."
            ),
            "fuentes": [],
        }
    if procedimiento["accion"] == "bloquear":
        proponer_bloqueo(alerta, procedimiento["automatico"])
    return {
        "gravedad": gravedad,
        "accion": procedimiento["accion"],
        "resumen": (
            f"Segun {procedimiento['archivo']}, la accion para la "
            f"direccion {alerta['origen']} es {procedimiento['accion']}."
        ),
        "fuentes": [procedimiento["archivo"]],
    }


def consultar_bloqueo(alerta_id):
    """Devuelve el bloqueo de una alerta."""
    if alerta_id in BLOQUEOS:
        return BLOQUEOS[alerta_id]
    # Respuesta provisional para una alerta que no tiene bloqueo.
    return {
        "alerta_id": alerta_id,
        "direccion": "",
        "estado": "sin bloqueo",
        "modo": modo_actual(),
        "decidido_por": "",
        "fecha": "",
        "vence_en": 0,
    }


def decidir(alerta_id, decision):
    """Registra la decisión de una persona sobre un bloqueo pendiente."""
    bloqueo = consultar_bloqueo(alerta_id)
    # Solo cambia un bloqueo pendiente, y solo con una decisión conocida.
    if bloqueo["estado"] != "pendiente" or decision not in ESTADOS:
        return bloqueo
    bloqueo["estado"] = ESTADOS[decision]
    bloqueo["decidido_por"] = "persona"
    bloqueo["fecha"] = ahora()
    return bloqueo

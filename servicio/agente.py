"""Agente que analiza una alerta con Gemini y lleva su decisión de bloqueo.

El trabajo se reparte en un grafo de LangGraph con cinco pasos:
  analizar   -> la cadena de cadena.py consulta a Gemini con la alerta y el
                procedimiento de su firma y entrega la gravedad, la acción,
                un resumen y las fuentes;
  verificar  -> la propuesta se ajusta a lo que el procedimiento permite;
  proponer   -> si la acción es bloquear, se anota el bloqueo como pendiente;
  supervisar -> el agente aprueba el bloqueo si el modo y el procedimiento
                se lo permiten; si no, el grafo se detiene con interrupt()
                hasta que una persona aprueba o rechaza, o hasta que el modo
                pasa a automático y el agente lo retoma;
  registrar  -> la decisión queda escrita en el registro de decisiones.
"""
import json
import os
from datetime import datetime, timezone
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from servicio import cadena, config

# Estado en que queda un bloqueo según lo que decide la persona.
ESTADOS = {"aprobar": "aprobado", "rechazar": "rechazado"}

# Aviso con que el agente retoma un bloqueo pendiente cuando el modo pasa a
# automático. No es una decisión de una persona.
RETOMAR = "retomar"

# Propuesta de la cadena para cada alerta ya analizada. El modelo se
# consulta una sola vez por alerta.
PROPUESTAS = {}


class Estado(TypedDict):
    # Alerta que se analiza.
    alerta: dict
    # Procedimiento de su firma; vacío si la firma no tiene.
    procedimiento: dict
    # Modo de decisión: supervisado o automatico.
    modo: str
    # Lo que propuso la cadena a partir de la respuesta del modelo.
    propuesta: dict
    # Gravedad, acción, resumen y fuentes, ya verificados.
    analisis: dict
    # Bloqueo de la dirección de origen; vacío si la acción no es bloquear.
    bloqueo: dict


def ahora():
    """Devuelve la fecha y hora actual, en formato ISO."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def analizar(estado: Estado):
    """Obtiene de la cadena la propuesta para la alerta."""
    alerta = estado["alerta"]
    if alerta["id"] not in PROPUESTAS:
        PROPUESTAS[alerta["id"]] = cadena.ejecutar(alerta)
    return {"propuesta": PROPUESTAS[alerta["id"]]}


def verificar(estado: Estado):
    """Ajusta la propuesta de la cadena a lo que el procedimiento permite."""
    propuesta = estado["propuesta"]
    procedimiento = estado["procedimiento"]
    # Para bloquear hacen falta tres cosas: que el modelo lo proponga, que
    # cite el procedimiento y que el procedimiento indique bloquear. Si
    # falta alguna, la alerta se escala a una persona.
    accion = "escalar"
    if (
        propuesta["accion"] == "bloquear"
        and propuesta["fuentes"]
        and procedimiento["accion"] == "bloquear"
    ):
        accion = "bloquear"
    return {
        "analisis": {
            "gravedad": propuesta["gravedad"],
            "accion": accion,
            "resumen": propuesta["resumen"],
            "fuentes": propuesta["fuentes"],
        }
    }


def proponer(estado: Estado):
    """Anota el bloqueo de la dirección de origen, pendiente de decisión."""
    if estado["analisis"]["accion"] != "bloquear":
        return {"bloqueo": {}}
    return {
        "bloqueo": {
            "alerta_id": estado["alerta"]["id"],
            "direccion": estado["alerta"]["origen"],
            "estado": "pendiente",
            "modo": estado["modo"],
            "decidido_por": "",
            "fecha": "",
            "vence_en": config.SEGUNDOS_BLOQUEO,
        }
    }


def decidir_pendiente(decision, autorizado):
    """Devuelve cómo queda un bloqueo pendiente con lo que llegó.

    Con la decisión de una persona, queda aprobado o rechazado por ella. Con
    el aviso de que el modo pasó a automático, lo aprueba el agente, y solo
    si el procedimiento autoriza el bloqueo sin esperar a una persona.
    """
    if decision == RETOMAR:
        if not autorizado:
            raise ValueError(
                "El procedimiento no autoriza el bloqueo automatico."
            )
        return {
            "estado": "aprobado",
            "modo": "automatico",
            "decidido_por": "agente",
        }
    return {"estado": ESTADOS[decision], "decidido_por": "persona"}


def supervisar(estado: Estado):
    """Decide el bloqueo: el agente si puede y, si no, una persona."""
    if not estado["bloqueo"]:
        return {}
    bloqueo = dict(estado["bloqueo"])
    autorizado = estado["procedimiento"]["automatico"]
    if bloqueo["modo"] == "automatico" and autorizado:
        # El modo es automático y el procedimiento autoriza el bloqueo sin
        # esperar a una persona.
        bloqueo["estado"] = "aprobado"
        bloqueo["decidido_por"] = "agente"
    else:
        # El grafo se detiene aquí. Sigue cuando llega la decisión de una
        # persona, "aprobar" o "rechazar", o el aviso de que el modo pasó
        # a automático.
        decision = interrupt(
            {
                "motivo": "aprobar el bloqueo de una direccion",
                "alerta_id": bloqueo["alerta_id"],
                "direccion": bloqueo["direccion"],
            }
        )
        bloqueo.update(decidir_pendiente(decision, autorizado))
    bloqueo["fecha"] = ahora()
    return {"bloqueo": bloqueo}


def registrar(estado: Estado):
    """Escribe la decisión como una línea del registro de decisiones."""
    if not estado["bloqueo"]:
        return {}
    ruta = config.ruta_decisiones()
    carpeta = os.path.dirname(ruta)
    if carpeta:
        os.makedirs(carpeta, exist_ok=True)
    with open(ruta, "a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(estado["bloqueo"]) + "\n")
    return {}


# El grafo: los cinco pasos, uno después del otro.
grafo = StateGraph(Estado)
grafo.add_node("analizar", analizar)
grafo.add_node("verificar", verificar)
grafo.add_node("proponer", proponer)
grafo.add_node("supervisar", supervisar)
grafo.add_node("registrar", registrar)
grafo.add_edge(START, "analizar")
grafo.add_edge("analizar", "verificar")
grafo.add_edge("verificar", "proponer")
grafo.add_edge("proponer", "supervisar")
grafo.add_edge("supervisar", "registrar")
grafo.add_edge("registrar", END)

# El estado de cada ejecución se guarda en memoria, por su thread_id.
agente = grafo.compile(checkpointer=InMemorySaver())

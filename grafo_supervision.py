"""Punto de supervisión humana para activar una nueva versión de prompt.

Antes de activar en producción la nueva versión del prompt del flujo RAG,
el grafo se detiene con interrupt() y espera la decisión de una persona:
  - Command(resume=True)  -> la versión se activa.
  - Command(resume=False) -> se rechaza y se mantiene la anterior.
Cada ejecución usa su propio thread_id: uno ya resuelto no vuelve a pedir
aprobación.

Requiere: pip install langgraph
Ejecutar con: python grafo_supervision.py
"""
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

# Huella de la versión nueva, copiada como texto desde la salida de
# registro_prompts.py: este archivo no importa el registro.
HUELLA_NUEVA = "c10e71aebf9d"


class EstadoDespliegue(TypedDict):
    huella_nueva: str
    aprobado: bool


def proponer(estado: EstadoDespliegue):
    return {}


def supervisar(estado: EstadoDespliegue):
    decision = interrupt({
        "motivo": "aprobar nueva version de prompt en produccion",
        "huella_propuesta": estado["huella_nueva"],
    })
    return {"aprobado": decision}


def aplicar(estado: EstadoDespliegue):
    if estado["aprobado"]:
        print("version", estado["huella_nueva"], "activada")
    else:
        print("version", estado["huella_nueva"], "rechazada, se mantiene la anterior")
    return {}


grafo = StateGraph(EstadoDespliegue)
grafo.add_node("proponer", proponer)
grafo.add_node("supervisar", supervisar)
grafo.add_node("aplicar", aplicar)
grafo.add_edge(START, "proponer")
grafo.add_edge("proponer", "supervisar")
grafo.add_edge("supervisar", "aplicar")
grafo.add_edge("aplicar", END)

app_despliegue = grafo.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    # --- Camino de aprobación ---
    config = {"configurable": {"thread_id": "mi-despliegue-1"}}
    resultado = app_despliegue.invoke(
        {"huella_nueva": HUELLA_NUEVA, "aprobado": False}, config=config
    )
    print("1) tras invocar:", resultado)  # trae "__interrupt__": aún no se aplicó
    snapshot = app_despliegue.get_state(config)
    print("2) pendiente:", snapshot.interrupts[0].value)
    resultado = app_despliegue.invoke(Command(resume=True), config=config)  # booleano, no "si"
    print("3) tras aprobar:", resultado)

    # --- Camino de rechazo (otro thread_id: no se reusa un grafo ya resuelto) ---
    config2 = {"configurable": {"thread_id": "mi-despliegue-2"}}
    app_despliegue.invoke({"huella_nueva": HUELLA_NUEVA, "aprobado": False}, config=config2)
    resultado = app_despliegue.invoke(Command(resume=False), config=config2)
    print("4) tras rechazar:", resultado)

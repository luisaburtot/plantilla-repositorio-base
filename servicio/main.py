"""Capa HTTP del analista de alertas.

Cada endpoint recibe los datos ya validados, llama a una función de
logica.py y devuelve el resultado con la forma de su modelo. Aquí no hay
lógica de negocio.

Arrancar desde la raíz del repositorio: uvicorn servicio.main:app --reload
"""
from fastapi import FastAPI

from servicio import logica
from servicio.esquemas import Alerta, Analisis, Bloqueo, Decision

app = FastAPI(
    title="Analista de alertas",
    version="0.1.0",
    description=(
        "Lista las alertas del detector de intrusos, las analiza con el "
        "procedimiento de su firma y registra la decision de bloqueo."
    ),
)


@app.get("/salud", tags=["sistema"], summary="Comprobar el servicio")
def salud():
    return {"estado": "ok"}


@app.get(
    "/alertas",
    response_model=list[Alerta],
    tags=["alertas"],
    summary="Listar las alertas",
)
def listar_alertas():
    """Devuelve las alertas del detector, cada una con su ruta de triaje."""
    return logica.listar_alertas()


@app.post(
    "/alertas/{alerta_id}/analisis",
    response_model=Analisis,
    tags=["analisis"],
    summary="Analizar una alerta",
)
def analizar_alerta(alerta_id: str):
    """Devuelve la gravedad, la accion recomendada y sus fuentes."""
    return logica.analizar(alerta_id)


@app.get(
    "/alertas/{alerta_id}/decision",
    response_model=Bloqueo,
    tags=["decision"],
    summary="Consultar el bloqueo de una alerta",
)
def consultar_decision(alerta_id: str):
    """Devuelve el bloqueo propuesto para la alerta y su estado."""
    return logica.consultar_bloqueo(alerta_id)


@app.post(
    "/alertas/{alerta_id}/decision",
    response_model=Bloqueo,
    tags=["decision"],
    summary="Aprobar o rechazar un bloqueo",
)
def decidir(alerta_id: str, decision: Decision):
    """Registra la decision de una persona sobre el bloqueo pendiente."""
    return logica.decidir(alerta_id, decision.decision)

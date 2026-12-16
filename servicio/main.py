"""Capa HTTP del analista de alertas.

Cada endpoint recibe los datos ya validados, llama a una función de
logica.py y devuelve el resultado con la forma de su modelo. Aquí no hay
lógica de negocio: lo único que se decide es el código de estado, un 404
cuando la lógica no encuentra lo que se pide.

Arrancar desde la raíz del repositorio: uvicorn servicio.main:app --reload
"""
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path

from servicio import config, logica
from servicio.errores import registrar
from servicio.esquemas import (
    Alerta,
    Analisis,
    Bloqueo,
    Decision,
    ErrorRespuesta,
)

app = FastAPI(
    title="Analista de alertas",
    version="0.2.0",
    description=(
        "Lista las alertas del detector de intrusos, las analiza con el "
        "procedimiento de su firma y registra la decision de bloqueo."
    ),
)
registrar(app)

# Errores que puede devolver un endpoint que recibe una alerta.
ERRORES = {
    404: {
        "model": ErrorRespuesta,
        "description": "El recurso no existe.",
    },
    422: {"model": ErrorRespuesta, "description": "Entrada invalida."},
}


@app.get("/salud", tags=["sistema"], summary="Comprobar el servicio")
def salud():
    """Dice que el servicio responde, su entorno y si tiene clave."""
    # Se informa si hay clave configurada, nunca cuál es.
    modelo = (
        "configurado" if config.modelo_configurado() else "sin clave"
    )
    return {
        "estado": "ok",
        "entorno": config.entorno(),
        "modelo": modelo,
    }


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
    responses=ERRORES,
)
def analizar_alerta(
    alerta_id: Annotated[
        str,
        Path(
            pattern=r"^A-\d{3,}$",
            description="Identificador con formato A-000.",
            examples=["A-001"],
        ),
    ],
):
    """Devuelve la gravedad, la accion recomendada y sus fuentes."""
    analisis = logica.analizar(alerta_id)
    if analisis is None:
        raise HTTPException(404, f"No existe la alerta {alerta_id}.")
    return analisis


@app.get(
    "/alertas/{alerta_id}/decision",
    response_model=Bloqueo,
    tags=["decision"],
    summary="Consultar el bloqueo de una alerta",
    responses=ERRORES,
)
def consultar_decision(
    alerta_id: Annotated[
        str,
        Path(
            pattern=r"^A-\d{3,}$",
            description="Identificador con formato A-000.",
            examples=["A-001"],
        ),
    ],
):
    """Devuelve el bloqueo propuesto para la alerta y su estado."""
    bloqueo = logica.consultar_bloqueo(alerta_id)
    if bloqueo is None:
        raise HTTPException(
            404, f"No hay un bloqueo propuesto para la alerta {alerta_id}."
        )
    return bloqueo


@app.post(
    "/alertas/{alerta_id}/decision",
    response_model=Bloqueo,
    tags=["decision"],
    summary="Aprobar o rechazar un bloqueo",
    responses=ERRORES,
)
def decidir(
    alerta_id: Annotated[
        str,
        Path(
            pattern=r"^A-\d{3,}$",
            description="Identificador con formato A-000.",
            examples=["A-001"],
        ),
    ],
    decision: Decision,
):
    """Registra la decision de una persona sobre el bloqueo pendiente."""
    bloqueo = logica.decidir(alerta_id, decision.decision)
    if bloqueo is None:
        raise HTTPException(
            404, f"No hay un bloqueo propuesto para la alerta {alerta_id}."
        )
    return bloqueo

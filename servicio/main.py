"""Capa HTTP del analista de alertas.

Cada endpoint recibe los datos ya validados, llama a una función de
logica.py y devuelve el resultado con la forma de su modelo. Aquí no hay
lógica de negocio: lo único que se decide es el código de estado, un 404
cuando la lógica no encuentra lo que se pide. Los errores del modelo los
convierte errores.py en un 503 o un 502.

Además de las alertas, su análisis y su decisión, hay operaciones para
pedir la explicación de una alerta con la documentación de Suricata, para
ver y cambiar el modo de decisión y para leer el registro de respuestas.

Arrancar desde la raíz del repositorio, con la clave del archivo .env:
    uvicorn servicio.main:app --env-file .env
"""
import logging
import threading
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path

from servicio import cadena, config, logica
from servicio.errores import registrar
from servicio.esquemas import (
    Alerta,
    Analisis,
    Bloqueo,
    CambioDeModo,
    Decision,
    Documentacion,
    ErrorRespuesta,
    Explicacion,
    Modo,
    Respuesta,
)


@asynccontextmanager
async def ciclo_de_vida(app):
    """Prepara el servicio al arrancar.

    Hace que sus avisos se muestren junto a los de uvicorn y, si la
    configuración lo pide, pone en marcha el vigilante y el explicador.
    """
    logging.getLogger("servicio").setLevel(logging.INFO)
    logging.getLogger("servicio").addHandler(logging.StreamHandler())
    if config.vigilancia():
        # Hilos aparte, que terminan junto con el servicio.
        threading.Thread(target=logica.vigilar, daemon=True).start()
        threading.Thread(target=logica.explicador, daemon=True).start()
    yield


app = FastAPI(
    title="Analista de alertas",
    version="0.4.0",
    description=(
        "Lista las alertas del detector de intrusos, las analiza con un "
        "agente que usa Gemini y el procedimiento de su firma, las explica "
        "con la documentacion de Suricata y registra la decision de "
        "bloqueo."
    ),
    lifespan=ciclo_de_vida,
)
registrar(app)

# Formato del identificador de una alerta: la letra A, un guion y al menos
# tres cifras del 0 al 9. Se escribe [0-9] porque \d acepta también las
# cifras de otros alfabetos.
FORMATO_ID = r"^A-[0-9]{3,}$"

# Errores que puede devolver un endpoint que recibe una alerta.
ERRORES = {
    404: {
        "model": ErrorRespuesta,
        "description": "El recurso no existe.",
    },
    422: {"model": ErrorRespuesta, "description": "Entrada invalida."},
}

# Errores que suma el endpoint que consulta al modelo.
ERRORES_DEL_MODELO = {
    502: {
        "model": ErrorRespuesta,
        "description": "El modelo respondio sin el formato pedido.",
    },
    503: {
        "model": ErrorRespuesta,
        "description": "El modelo no esta disponible.",
    },
}


@app.get("/salud", tags=["sistema"], summary="Comprobar el servicio")
def salud():
    """Dice que el servicio responde, su modo y qué modelo atiende.

    No consulta a Gemini. Sin clave sigue respondiendo 200, porque la lista
    de alertas y las decisiones no dependen del modelo.
    """
    # Se informa si hay clave configurada, nunca cuál es.
    if config.modelo_configurado():
        modelo = "configurado"
        # El modelo que atiende los análisis es el de la configuración.
        activo = config.nombre_modelo()
    else:
        modelo = "sin clave"
        activo = "ninguno"
    return {
        "estado": "ok",
        "entorno": config.entorno(),
        "modelo": modelo,
        "modelo_activo": activo,
        "modo": logica.modo_actual(),
    }


@app.get(
    "/alertas",
    response_model=list[Alerta],
    tags=["alertas"],
    summary="Listar las alertas",
)
def listar_alertas():
    """Devuelve las alertas del detector, con su análisis y su bloqueo."""
    return logica.alertas_con_estado()


@app.post(
    "/alertas/{alerta_id}/analisis",
    response_model=Analisis,
    tags=["analisis"],
    summary="Analizar una alerta",
    responses={**ERRORES, **ERRORES_DEL_MODELO},
)
def analizar_alerta(
    alerta_id: Annotated[
        str,
        Path(
            pattern=FORMATO_ID,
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
            pattern=FORMATO_ID,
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
            pattern=FORMATO_ID,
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


@app.post(
    "/alertas/{alerta_id}/explicacion",
    response_model=Explicacion,
    tags=["analisis"],
    summary="Explicar una alerta con la documentacion de Suricata",
    responses={**ERRORES, **ERRORES_DEL_MODELO},
)
def explicar_alerta(
    alerta_id: Annotated[
        str,
        Path(
            pattern=FORMATO_ID,
            description="Identificador con formato A-000.",
            examples=["A-001"],
        ),
    ],
):
    """Devuelve como detecto Suricata la alerta y que documentacion cita.

    Una explicacion con datos sin respaldo no se muestra: llega un aviso,
    sin citas, y se puede pedir otra vez.
    """
    try:
        explicacion = logica.explicar(alerta_id)
    except cadena.SinDocumentacion as error:
        raise HTTPException(404, str(error))
    if explicacion is None:
        raise HTTPException(404, f"No existe la alerta {alerta_id}.")
    return explicacion


@app.get(
    "/documentacion",
    response_model=Documentacion,
    tags=["sistema"],
    summary="Consultar la documentacion descargada",
)
def consultar_documentacion():
    """Dice que documentacion de Suricata tiene el servicio."""
    return logica.documentacion()


@app.get(
    "/modo",
    response_model=Modo,
    tags=["decision"],
    summary="Consultar el modo de decision",
)
def consultar_modo():
    """Devuelve el modo vigente, quien lo fijo y cuando."""
    return logica.estado_del_modo()


@app.put(
    "/modo",
    response_model=Modo,
    tags=["decision"],
    summary="Cambiar el modo de decision",
    responses={422: ERRORES[422]},
)
def cambiar_modo(cambio: CambioDeModo):
    """Cambia el modo para las alertas que se analicen desde ahora.

    Al pasar a automatico, el agente aprueba ademas los bloqueos pendientes
    que su procedimiento autoriza. Los demas siguen esperando a una persona.
    """
    return logica.cambiar_modo(cambio.modo)


@app.get(
    "/respuestas",
    response_model=list[Respuesta],
    tags=["decision"],
    summary="Leer el registro de respuestas",
)
def listar_respuestas():
    """Devuelve los bloqueos decididos y los cambios de modo."""
    return logica.respuestas()

"""Agente de envíos de la Unidad 2.4 (Bloques 21 a 23).

Junta, en un solo archivo, lo que construyen las lecciones:
  - Bloque 21/22: agente con create_tool_calling_agent y AgentExecutor,
    herramientas calcular_costo_envio y consultar_estado_envio_con_historial
    (con args_schema), y memoria con RunnableWithMessageHistory.
  - Bloque 23: generar_reembolso con aprobación humana (esperar_aprobacion,
    con límite de tiempo) y registro de la decisión (registrar_aprobacion);
    traza persistente en trazas_agente.jsonl (registrar_traza) y primera
    revisión automática (marcar_repeticiones_sospechosas).

Ejecutar desde una terminal real (Linux o macOS; select() no funciona sobre
stdin en Windows):
    python mi_agente.py
Cuando el agente pida aprobar un reembolso, escribe s o n y presiona Enter.
"""

import json
import select
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent

load_dotenv()
modelo = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite")


# ---------------------------------------------------------------------------
# Bloque 23: aprobación humana con límite de tiempo, y registro de la decisión
# ---------------------------------------------------------------------------

registro_aprobaciones = []


def esperar_aprobacion(
    mensaje: str,
    tiempo_limite_segundos: int = 300
) -> bool:
    # en un sistema real, esto consultaría un panel de aprobaciones en vez
    # de la consola; aquí, select() espera una respuesta por teclado hasta
    # agotar tiempo_limite_segundos
    print(mensaje)
    listo, _, _ = select.select(
        [sys.stdin], [], [], tiempo_limite_segundos
    )
    if not listo:
        return False  # sin respuesta a tiempo: "no aprobado" es lo seguro
    respuesta = sys.stdin.readline()
    return respuesta.strip().lower() == "s"


def registrar_aprobacion(
    herramienta: str,
    argumentos: dict,
    aprobado: bool,
) -> None:
    registro_aprobaciones.append({
        "herramienta": herramienta,
        "argumentos": argumentos,
        "aprobado": aprobado,
        "momento": datetime.now().isoformat(),
    })


# ---------------------------------------------------------------------------
# Herramientas (Bloques 21, 22 y 23)
# ---------------------------------------------------------------------------

class ArgumentosConsultaEnvio(BaseModel):
    numero_seguimiento: str = Field(
        description="Número de seguimiento del envío."
    )
    incluir_historial: bool = Field(
        default=False,
        description="Si es True, incluye el historial completo."
    )


ESTADOS = {
    "AR12345": {
        "actual": "en tránsito, llega en 2 días",
        "historial": [
            "recibido en depósito",
            "en tránsito",
        ],
    },
}


@tool(
    "consultar_estado_envio_con_historial",
    args_schema=ArgumentosConsultaEnvio
)
def consultar_estado_envio_detallado(
    numero_seguimiento: str,
    incluir_historial: bool = False
) -> str:
    """Consulta el estado de un envío, con la
    opción de incluir su historial completo."""
    envio = ESTADOS.get(numero_seguimiento)
    if envio is None:
        return (
            f"No se encontró un envío con el "
            f"número {numero_seguimiento}."
        )
    if not incluir_historial:
        return envio["actual"]
    historial = ", ".join(envio["historial"])
    return f"{envio['actual']} (historial: {historial})"


@tool
def calcular_costo_envio(
    peso_kg: float,
    distancia_km: float
) -> str:
    """Calcula el costo estimado de un envío
    según su peso y la distancia a recorrer.
    Usar cuando el usuario pregunta cuánto va a
    costar enviar algo."""
    costo = 500 + (peso_kg * 120) + (distancia_km * 3)
    return f"El costo estimado es de ${costo:.2f}."


@tool
def generar_reembolso(numero_pedido: str, monto: float) -> str:
    """Genera un reembolso para un pedido. Acción
    irreversible: requiere aprobación humana antes
    de ejecutarse."""
    mensaje = (
        f"El agente quiere reembolsar ${monto} "
        f"para el pedido {numero_pedido}. "
        f"¿Aprobar? (s/n): "
    )
    aprobado = esperar_aprobacion(mensaje)
    registrar_aprobacion(
        herramienta="generar_reembolso",
        argumentos={"numero_pedido": numero_pedido, "monto": monto},
        aprobado=aprobado,
    )
    if not aprobado:
        return (
            "Reembolso no aprobado por el "
            "supervisor humano."
        )
    # ... lógica real del reembolso ...
    return (
        f"Reembolso de ${monto} generado para "
        f"el pedido {numero_pedido}."
    )


# ---------------------------------------------------------------------------
# Agente y ejecutor, con historial en el prompt (Bloque 22)
# ---------------------------------------------------------------------------

herramientas = [
    consultar_estado_envio_detallado,
    calcular_costo_envio,
    generar_reembolso,
]

prompt_agente = ChatPromptTemplate.from_messages([
    (
        "system",
        "Eres un asistente que responde preguntas "
        "usando las herramientas disponibles cuando "
        "las necesites.",
    ),
    MessagesPlaceholder("chat_history"),
    ("human", "{entrada}"),
    MessagesPlaceholder("agent_scratchpad"),
])

agente = create_tool_calling_agent(
    modelo, herramientas, prompt_agente
)

# return_intermediate_steps=True: registrar_traza necesita las acciones
ejecutor_agente = AgentExecutor(
    agent=agente,
    tools=herramientas,
    verbose=True,
    return_intermediate_steps=True,
)


# ---------------------------------------------------------------------------
# Memoria entre interacciones (Bloque 22)
# ---------------------------------------------------------------------------

historiales = {}


def obtener_historial(session_id: str):
    if session_id not in historiales:
        historiales[session_id] = InMemoryChatMessageHistory()
    return historiales[session_id]


agente_con_memoria = RunnableWithMessageHistory(
    ejecutor_agente,
    obtener_historial,
    input_messages_key="entrada",
    history_messages_key="chat_history",
)


# ---------------------------------------------------------------------------
# Traza de decisión persistente y primera revisión (Bloque 23)
# ---------------------------------------------------------------------------

def registrar_traza(
    session_id: str,
    entrada: str,
    resultado: dict,
) -> None:
    """Guarda una interacción del agente como una
    línea JSON en trazas_agente.jsonl: qué se
    preguntó, qué herramientas se usaron y con qué
    argumentos, y la respuesta final. Si "resultado"
    no trae "intermediate_steps" (por ejemplo, con
    return_intermediate_steps=False), acciones queda
    como una lista vacía en vez de fallar."""
    registro = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "entrada": entrada,
        "acciones": [
            {
                "herramienta": accion.tool,
                "argumentos": accion.tool_input,
                "observacion": observacion,
            }
            for accion, observacion in resultado.get(
                "intermediate_steps", [])
        ],
        "respuesta_final": resultado["output"]
    }
    with open(
        "trazas_agente.jsonl", "a", encoding="utf-8"
    ) as archivo:
        archivo.write(
            json.dumps(registro, ensure_ascii=False)
            + "\n"
        )


def marcar_repeticiones_sospechosas(
    archivo: str = "trazas_agente.jsonl",
) -> None:
    """Recorre un archivo de trazas y marca las
    sesiones donde la misma herramienta se invocó
    varias veces seguidas: un candidato a revisar a
    mano, no una conclusión definitiva."""
    try:
        with open(archivo, encoding="utf-8") as f:
            registros = [
                json.loads(linea) for linea in f
            ]
    except FileNotFoundError:
        print(
            f"No se encontró '{archivo}'. Corre "
            "registrar_traza al menos una vez antes "
            "de revisar repeticiones."
        )
        return
    for registro in registros:
        herramientas_usadas = [
            a["herramienta"]
            for a in registro.get("acciones", [])
        ]
        for i in range(1, len(herramientas_usadas)):
            if herramientas_usadas[i] == herramientas_usadas[i - 1]:
                print(
                    f"Revisar: {registro['session_id']} usó "
                    f"'{herramientas_usadas[i]}' dos veces seguidas"
                )
                break


if __name__ == "__main__":
    # Las dos entradas de los ejemplos de traza de la actividad core:
    # una de riesgo bajo y una de riesgo alto.
    config = {"configurable": {"session_id": "cliente_123"}}
    entrada = "¿Cuánto cuesta enviar 2kg a 300km?"
    resultado = agente_con_memoria.invoke({"entrada": entrada}, config)
    print(resultado["output"])
    registrar_traza("cliente_123", entrada, resultado)

    config = {"configurable": {"session_id": "cliente_456"}}
    entrada = "Reembolsa el pedido P1 por $100"
    resultado = agente_con_memoria.invoke({"entrada": entrada}, config)
    print(resultado["output"])
    registrar_traza("cliente_456", entrada, resultado)

    print("registro:", registro_aprobaciones)
    marcar_repeticiones_sospechosas()

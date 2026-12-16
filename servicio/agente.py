"""Agente que analiza una alerta con Gemini y lleva su decisión de bloqueo.

El trabajo se reparte en un grafo de LangGraph con cinco pasos:
  analizar   -> Gemini lee la alerta y el procedimiento de su firma y
                propone la gravedad, la acción, un resumen y las fuentes;
  verificar  -> la propuesta se ajusta a lo que el procedimiento permite;
  proponer   -> si la acción es bloquear, se anota el bloqueo como pendiente;
  supervisar -> el agente aprueba el bloqueo si el modo y el procedimiento
                se lo permiten; si no, el grafo se detiene con interrupt()
                hasta que una persona aprueba o rechaza;
  registrar  -> la decisión queda escrita en el registro de decisiones.

El modelo recibe de la alerta solo campos de formato fijo: números,
direcciones y el nombre de la firma. El texto que escribe quien ataca, como
la dirección web pedida, no llega al modelo.
"""
import json
import os
from datetime import datetime, timezone
from typing import TypedDict

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from servicio import config

# Segundos que dura un bloqueo una vez aplicado.
SEGUNDOS_BLOQUEO = 60

# Valores que puede tomar la gravedad de un análisis.
GRAVEDADES = ("alta", "media", "baja")

# Estado en que queda un bloqueo según lo que decide la persona.
ESTADOS = {"aprobar": "aprobado", "rechazar": "rechazado"}

# Texto que recibe el modelo cuando la firma no tiene procedimiento.
SIN_PROCEDIMIENTO = "No hay procedimiento para esta firma."

# Instrucciones para el modelo. Las llaves marcan dónde van los datos.
PLANTILLA = PromptTemplate.from_template(
    "Eres el analista de alertas de un detector de intrusos.\n"
    "Analiza la alerta usando solo el procedimiento que se entrega. "
    "No uses otra informacion.\n"
    "Responde solo con un objeto JSON, sin texto antes ni despues, con "
    "estas claves:\n"
    '- "gravedad": alta, media o baja, segun la severidad de la firma '
    "(1 es alta, 2 es media y 3 es baja).\n"
    '- "accion": bloquear o escalar. Es la accion que indica la linea '
    '"Acción:" del procedimiento. Si el procedimiento pide que una persona '
    "confirme antes de bloquear, la accion sigue siendo bloquear: de esa "
    "confirmacion se ocupa el servicio.\n"
    '- "resumen": una o dos frases en español que expliquen la alerta y '
    "lo que indica el procedimiento.\n"
    '- "fuentes": lista con el nombre del archivo del procedimiento '
    "usado, o lista vacia si no hay procedimiento.\n"
    "Si no hay procedimiento para la firma, la accion es escalar y las "
    "fuentes van vacias.\n\n"
    "Alerta:\n{alerta}\n\nProcedimiento:\n{procedimiento}\n"
)

# Propuesta del modelo para cada alerta ya analizada. El modelo se consulta
# una sola vez por alerta.
PROPUESTAS = {}


class ModeloNoDisponible(Exception):
    """No se pudo obtener una respuesta de Gemini."""


class RespuestaInvalida(Exception):
    """Gemini respondió, pero no con el formato pedido."""


class Estado(TypedDict):
    # Alerta que se analiza.
    alerta: dict
    # Procedimiento de su firma; vacío si la firma no tiene.
    procedimiento: dict
    # Modo de decisión: supervisado o automatico.
    modo: str
    # Lo que propuso el modelo, tal como lo respondió.
    propuesta: dict
    # Gravedad, acción, resumen y fuentes, ya verificados.
    analisis: dict
    # Bloqueo de la dirección de origen; vacío si la acción no es bloquear.
    bloqueo: dict


def ahora():
    """Devuelve la fecha y hora actual, en formato ISO."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def texto_alerta(alerta):
    """Arma el texto de la alerta que recibe el modelo."""
    return (
        f"identificador: {alerta['id']}\n"
        f"firma: {alerta['firma']}\n"
        f"nombre de la firma: {alerta['nombre']}\n"
        f"severidad: {alerta['severidad']}\n"
        f"direccion de origen: {alerta['origen']}\n"
        f"direccion de destino: {alerta['destino']}"
    )


def texto_procedimiento(procedimiento):
    """Arma el texto del procedimiento que recibe el modelo."""
    if not procedimiento:
        return SIN_PROCEDIMIENTO
    return f"Archivo: {procedimiento['archivo']}\n{procedimiento['texto']}"


def leer_json(texto):
    """Devuelve el objeto JSON que trae la respuesta del modelo."""
    # La respuesta puede venir rodeada de otros caracteres: se toma lo que
    # hay entre la primera llave y la última.
    inicio = texto.find("{")
    fin = texto.rfind("}")
    try:
        datos = json.loads(texto[inicio:fin + 1])
    except ValueError:
        raise RespuestaInvalida("La respuesta del modelo no es JSON.")
    if not isinstance(datos, dict):
        raise RespuestaInvalida("La respuesta del modelo no es un objeto.")
    return datos


def consultar_modelo(alerta, procedimiento):
    """Pide a Gemini el análisis de una alerta y devuelve su propuesta."""
    try:
        # El cliente de Gemini se crea aquí, al usarlo, y no al importar.
        modelo = ChatGoogleGenerativeAI(
            model=config.nombre_modelo(),
            google_api_key=config.clave_modelo(),
            timeout=30,
            max_retries=1,
        )
        cadena = PLANTILLA | modelo | StrOutputParser()
        texto = cadena.invoke(
            {
                "alerta": texto_alerta(alerta),
                "procedimiento": texto_procedimiento(procedimiento),
            }
        )
    except config.ConfiguracionIncompleta as error:
        raise ModeloNoDisponible(str(error))
    except Exception as error:
        # Clave rechazada, cuota agotada o sin conexión. Se informa el tipo
        # de error y no su mensaje.
        raise ModeloNoDisponible(
            f"Gemini no respondio ({type(error).__name__})."
        )
    return leer_json(texto)


def analizar(estado: Estado):
    """Obtiene la propuesta del modelo para la alerta."""
    alerta = estado["alerta"]
    if alerta["id"] not in PROPUESTAS:
        PROPUESTAS[alerta["id"]] = consultar_modelo(
            alerta, estado["procedimiento"]
        )
    return {"propuesta": PROPUESTAS[alerta["id"]]}


def verificar(estado: Estado):
    """Ajusta la propuesta del modelo a lo que el procedimiento permite."""
    propuesta = estado["propuesta"]
    procedimiento = estado["procedimiento"]
    # La gravedad y la acción se comparan en minúsculas y sin espacios.
    gravedad = str(propuesta.get("gravedad")).strip().lower()
    propuesto = str(propuesta.get("accion")).strip().lower()
    resumen = propuesta.get("resumen")
    if gravedad not in GRAVEDADES or not isinstance(resumen, str):
        # Una propuesta que no sirve no se guarda: la próxima vez se vuelve
        # a consultar al modelo.
        PROPUESTAS.pop(estado["alerta"]["id"], None)
        raise RespuestaInvalida(
            "La respuesta del modelo no trae gravedad o resumen validos."
        )
    # Las fuentes pueden venir como lista o como un solo texto, y con la
    # carpeta delante del nombre: se toma el nombre de cada archivo.
    citadas = propuesta.get("fuentes")
    if isinstance(citadas, str):
        citadas = [citadas]
    if not isinstance(citadas, list):
        citadas = []
    citadas = [os.path.basename(str(fuente).strip()) for fuente in citadas]
    # Solo vale como fuente el procedimiento de la firma, y solo si el
    # modelo lo citó.
    fuentes = []
    if procedimiento and procedimiento["archivo"] in citadas:
        fuentes = [procedimiento["archivo"]]
    # Para bloquear hacen falta tres cosas: que el modelo lo proponga, que
    # cite el procedimiento y que el procedimiento indique bloquear. Si
    # falta alguna, la alerta se escala a una persona.
    accion = "escalar"
    if (
        propuesto == "bloquear"
        and fuentes
        and procedimiento["accion"] == "bloquear"
    ):
        accion = "bloquear"
    return {
        "analisis": {
            "gravedad": gravedad,
            "accion": accion,
            "resumen": resumen[:500],
            "fuentes": fuentes,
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
            "vence_en": SEGUNDOS_BLOQUEO,
        }
    }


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
        # persona: "aprobar" o "rechazar".
        decision = interrupt(
            {
                "motivo": "aprobar el bloqueo de una direccion",
                "alerta_id": bloqueo["alerta_id"],
                "direccion": bloqueo["direccion"],
            }
        )
        bloqueo["estado"] = ESTADOS[decision]
        bloqueo["decidido_por"] = "persona"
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

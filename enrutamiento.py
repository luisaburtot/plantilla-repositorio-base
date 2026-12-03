"""Bloques 19 y 20: enrutamiento condicional con manejo de errores por paso.

Un paso de clasificación decide si un mensaje de soporte es una pregunta, una
queja o una sugerencia, y una bifurcación lo manda a la ruta que corresponde.
La ruta de queja tiene un fallback, y procesar_mensaje_seguro envuelve la chain
completa en try/except.

Uso:
    python enrutamiento.py

Pruebas (desde la carpeta del proyecto):
    pytest test_enrutamiento.py test_orquestacion.py
"""

import logging

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import (
    RunnableBranch,
    RunnableLambda,
    RunnablePassthrough,
)

load_dotenv()
modelo = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 1) Clasificación de la entrada
# ---------------------------------------------------------------------------

plantilla_clasificacion = PromptTemplate.from_template(
    "Clasifica el siguiente mensaje de soporte en una sola "
    "palabra: pregunta, queja o sugerencia. Responde solo "
    "con esa palabra.\n\n{mensaje}"
)


def construir_paso_clasificacion(modelo):
    # .strip().lower() normaliza la respuesta: "Queja", "queja." o "Queja \n"
    # quedan como "queja" antes de que la bifurcación compare.
    return (
        plantilla_clasificacion
        | modelo
        | StrOutputParser()
        | (lambda texto: texto.strip().lower())
    )


# ---------------------------------------------------------------------------
# 2) Las tres rutas posibles
# ---------------------------------------------------------------------------

cadena_pregunta = (
    PromptTemplate.from_template(
        "Responde esta pregunta técnica con precisión:\n\n{mensaje}"
    )
    | modelo
    | StrOutputParser()
)

cadena_queja = (
    PromptTemplate.from_template(
        "Responde a esta queja con empatía, reconociendo el "
        "problema antes de ofrecer una solución:\n\n{mensaje}"
    )
    | modelo
    | StrOutputParser()
)

cadena_sugerencia = (
    PromptTemplate.from_template(
        "Agradece esta sugerencia y explica cómo se evaluará "
        "dentro del producto:\n\n{mensaje}"
    )
    | modelo
    | StrOutputParser()
)

# Bloque 20: respuesta de respaldo si la ruta de queja falla.
respuesta_generica = RunnableLambda(
    lambda x: (
        "Gracias por tu mensaje. Un miembro de nuestro "
        "equipo te va a responder pronto."
    )
)


def construir_cadena_queja_segura(cadena_queja):
    return cadena_queja.with_fallbacks([respuesta_generica])


# ---------------------------------------------------------------------------
# 3) La bifurcación que las conecta
# ---------------------------------------------------------------------------

def construir_cadena_con_enrutamiento(
    paso_clasificacion,
    cadena_queja=None,
    cadena_sugerencia=None,
    cadena_pregunta=None,
):
    # Una ruta que no se recibe queda en RunnablePassthrough(): nunca se
    # ejecuta si la bifurcación no la elige.
    cadena_queja = cadena_queja or RunnablePassthrough()
    cadena_sugerencia = cadena_sugerencia or RunnablePassthrough()
    cadena_pregunta = cadena_pregunta or RunnablePassthrough()
    # Condiciones en orden; la última, sin condición, es la ruta por defecto.
    bifurcacion = RunnableBranch(
        (lambda x: x["categoria"] == "queja", cadena_queja),
        (lambda x: x["categoria"] == "sugerencia", cadena_sugerencia),
        cadena_pregunta,
    )
    # assign agrega "categoria" al diccionario sin perder "mensaje".
    return (
        RunnablePassthrough.assign(categoria=paso_clasificacion)
        | bifurcacion
    )


# ---------------------------------------------------------------------------
# Bloque 20: red de seguridad para la chain completa
# ---------------------------------------------------------------------------

def procesar_mensaje_seguro(cadena, mensaje):
    try:
        return cadena.invoke({"mensaje": mensaje})
    except Exception as error:
        logger.error(f"Error procesando mensaje: {error}")
        return (
            "No pudimos procesar tu mensaje en este "
            "momento. Intenta de nuevo más tarde."
        )


# ---------------------------------------------------------------------------
# Las piezas reales, armadas con el modelo
# ---------------------------------------------------------------------------

paso_clasificacion = construir_paso_clasificacion(modelo)
cadena_queja_segura = construir_cadena_queja_segura(cadena_queja)
cadena_con_enrutamiento = construir_cadena_con_enrutamiento(
    paso_clasificacion=paso_clasificacion,
    cadena_queja=cadena_queja_segura,
    cadena_sugerencia=cadena_sugerencia,
    cadena_pregunta=cadena_pregunta,
)


if __name__ == "__main__":
    # Los tres mensajes de la lección. Dentro de este if para que importar el
    # archivo desde las pruebas no llame a la API.
    print(procesar_mensaje_seguro(
        cadena_con_enrutamiento, "¿Cómo cambio mi contraseña?"
    ))
    print(procesar_mensaje_seguro(
        cadena_con_enrutamiento, "La app se cierra cada vez que subo una foto."
    ))
    print(procesar_mensaje_seguro(
        cadena_con_enrutamiento, "Estaría bueno que la app tuviera modo oscuro."
    ))

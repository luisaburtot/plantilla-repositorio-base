"""Bloque 18: chain de tres pasos con LangChain.

Idea elegida de la lista de la actividad: traducir, resumir y dar formato.

  Paso 1, traducir:  pasa el texto de entrada al español, de forma natural.
  Paso 2, resumir:   toma la traducción y devuelve sus 2 o 3 ideas principales.
  Paso 3, formatear: toma esas ideas y las convierte en una lista de viñetas.

Cada paso usa la salida del anterior: el resumen trabaja sobre la traducción,
y el formato sobre el resumen.

Uso:
    python cadena_tres_pasos.py
"""

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser


def construir_cadena(modelo):
    # El modelo llega como parámetro, no se crea acá adentro: así las pruebas
    # pueden pasar un modelo falso en su lugar.

    # Paso 1: traducir el texto al español.
    plantilla_traducir = PromptTemplate.from_template(
        "Traduce el siguiente texto al español, de forma "
        "natural:\n\n{texto}"
    )
    paso_traducir = plantilla_traducir | modelo | StrOutputParser()

    # Paso 2: quedarse con las ideas principales de la traducción.
    plantilla_resumir = PromptTemplate.from_template(
        "Lee el siguiente texto y devuelve sus 2 o 3 ideas "
        "principales, una por línea, sin desarrollarlas:"
        "\n\n{traduccion}"
    )
    paso_resumir = plantilla_resumir | modelo | StrOutputParser()

    # Paso 3: dar formato de lista de viñetas.
    plantilla_formato = PromptTemplate.from_template(
        "Convierte estas ideas en una lista de viñetas "
        "markdown, sin introducción:\n\n{ideas}"
    )
    paso_formato = plantilla_formato | modelo | StrOutputParser()

    # Cada lambda toma el string que salió del paso anterior y lo envuelve en
    # el diccionario con el nombre de variable que espera la plantilla siguiente.
    return (
        paso_traducir
        | (lambda traduccion: {"traduccion": traduccion})
        | paso_resumir
        | (lambda ideas: {"ideas": ideas})
        | paso_formato
    )


if __name__ == "__main__":
    load_dotenv()
    modelo = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite")
    cadena = construir_cadena(modelo)

    texto_entrada = (
        "Large language models learn patterns from massive "
        "amounts of text during training, but they do not "
        "store exact copies of that text. Instead, they "
        "learn statistical relationships between words and "
        "concepts, which lets them generate new text "
        "without literally reproducing their training data."
    )

    resultado = cadena.invoke({"texto": texto_entrada})
    print(resultado)

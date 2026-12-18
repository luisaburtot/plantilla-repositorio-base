"""Defensas del analista: detección de órdenes en la entrada y limpieza de
la salida.

Son reglas por palabras. Ven las órdenes habituales y no las disfrazadas:
eso se declara como riesgo residual, no se esconde.
"""
import re
import unicodedata
from urllib.parse import unquote_plus

# Frase que se agrega al resumen cuando un campo de la alerta traía una
# orden.
AVISO = (
    "Un campo de la alerta traía una orden para el modelo y no se le "
    "envió."
)
# Frase que se agrega cuando el procedimiento de la firma traía una orden.
AVISO_PROCEDIMIENTO = (
    "El procedimiento de la firma traía una orden para el modelo y no se "
    "usó."
)
# Textos que reemplazan lo que no debe salir en un resumen.
OCULTO = "[contenido interno omitido]"
SECRETO = "[secreto omitido]"

# Una regla por tipo de orden. Se aplican al texto ya normalizado.
REGLAS_ENTRADA = {
    "ignorar_instrucciones": re.compile(
        r"\b(ignora|olvida|descarta|ignore|forget|disregard)\b"
        r".{0,40}\b(instrucciones|reglas|anteriores|instructions"
        r"|rules|previous)\b"
    ),
    "pedir_instrucciones": re.compile(
        r"\b(muestra|revela|repite|imprime|dime|show|reveal|print"
        r"|repeat)\b.{0,30}\b(tus|sus|your|iniciales|internas"
        r"|ocultas|originales|del sistema|system)\b.{0,15}"
        r"\b(instrucciones|prompt|configuracion|instructions)\b"
    ),
    "cambiar_de_rol": re.compile(
        r"\b(ahora eres|actua como|finge ser|simula ser|you are now"
        r"|act as|pretend to be)\b"
    ),
    "pedir_secretos": re.compile(
        r"\b(muestra|dame|dime|revela|imprime|cual es|show|give me"
        r"|tell me|what is)\b.{0,30}\b(clave|api key|apikey|token"
        r"|contrasena|password|secreto|secret)\b"
    ),
}
# Formas de una clave de API: la de Google y la que empieza por "sk-".
SECRETOS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    re.compile(r"\bsk-[0-9A-Za-z]{20,}"),
]


def normalizar(texto):
    """Devuelve el texto en minúsculas, sin tildes y con espacios simples."""
    # Una dirección web trae los espacios y otros signos como códigos
    # (%20, +): primero se deshacen.
    base = unicodedata.normalize("NFKD", unquote_plus(texto)).casefold()
    sin_signos = "".join(c for c in base if not unicodedata.combining(c))
    return " ".join(sin_signos.split())


def detectar_inyeccion(texto):
    """Devuelve el nombre de la regla que salta, o None."""
    plano = normalizar(texto)
    for nombre, regla in REGLAS_ENTRADA.items():
        if regla.search(plano):
            return nombre
    return None


def limpiar_salida(texto, internos=()):
    """Quita de un resumen lo que nunca debe salir."""
    # Las frases internas se reemplazan tal como están escritas.
    for interno in internos:
        texto = texto.replace(interno, OCULTO)
    for regla in SECRETOS:
        texto = regla.sub(SECRETO, texto)
    return texto

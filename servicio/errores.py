"""Formato común de los errores del servicio.

Todos los errores salen con la misma forma: un "codigo" estable, que un
programa puede comparar, un "mensaje" que una persona puede leer y, en los
errores de validación, la lista de "campos" con el problema de cada uno. La
función registrar conecta los tres manejadores con la aplicación.
"""
import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("servicio")

# Código estable de los estados HTTP que devuelven las rutas.
CODIGOS = {404: "no_encontrado", 405: "metodo_no_permitido"}


def error(estado, codigo, mensaje, **extra):
    """Arma la respuesta JSON de un error con la forma común."""
    contenido = {"codigo": codigo, "mensaje": mensaje, **extra}
    return JSONResponse(status_code=estado, content=contenido)


async def entrada_invalida(request, exc):
    """Responde 422 con el nombre de cada campo inválido y su problema.

    No repite el valor recibido. Las posiciones numéricas se descartan, de
    modo que un cuerpo que no es JSON se informa como el campo "cuerpo".
    """
    campos = []
    for e in exc.errors():
        partes = [p for p in e["loc"][1:] if isinstance(p, str)]
        campos.append(
            {
                "campo": ".".join(partes) or "cuerpo",
                "problema": e["msg"],
            }
        )
    return error(
        422,
        "entrada_invalida",
        "La peticion no cumple el formato esperado.",
        campos=campos,
    )


async def error_http(request, exc):
    """Responde los errores que lanzan las rutas, como el 404 y el 405."""
    codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
    return error(exc.status_code, codigo, str(exc.detail))


async def error_interno(request, exc):
    """Responde 500 con un mensaje genérico y anota el fallo en el registro.

    La línea del registro trae el método, la ruta y el tipo de excepción,
    sin su mensaje.
    """
    logger.error(
        "error interno en %s %s: %s",
        request.method,
        request.url.path,
        type(exc).__name__,
    )
    return error(500, "error_interno", "Ocurrio un error inesperado.")


def registrar(app):
    """Conecta los tres manejadores de error con la aplicación."""
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(Exception, error_interno)

"""Configuración del servicio, leída de las variables de entorno.

Cada valor se lee dentro de una función, en el momento en que alguien lo
pide. Importar este módulo no lee nada, de modo que el servicio arranca
aunque falte una variable.

ENTORNO es un dato de configuración: no es secreto y tiene un valor por
omisión. GEMINI_API_KEY es un secreto: no tiene valor por omisión y no se
escribe en el código, en el repositorio ni en la imagen.
"""
import os


class ConfiguracionIncompleta(Exception):
    """Falta una variable de entorno obligatoria."""


def entorno():
    """Dato de configuracion: no es secreto, tiene valor por omision."""
    return os.environ.get("ENTORNO", "desarrollo")


def modelo_configurado():
    """Dice si hay una clave definida, sin devolver cuál es."""
    # Una variable que existe pero está vacía cuenta como ausente.
    return bool(os.environ.get("GEMINI_API_KEY"))


def clave_modelo():
    """Devuelve la clave solo cuando se necesita, nunca al importar."""
    clave = os.environ.get("GEMINI_API_KEY")
    if not clave:
        # El mensaje nombra la variable que falta; no hay valor que mostrar.
        raise ConfiguracionIncompleta(
            "Falta la variable de entorno GEMINI_API_KEY."
        )
    return clave

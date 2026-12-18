"""Configuración del servicio, leída de las variables de entorno.

Cada valor se lee dentro de una función, en el momento en que alguien lo
pide. Importar este módulo no lee nada, de modo que el servicio arranca
aunque falte una variable.

GEMINI_API_KEY es un secreto: no tiene valor por omisión y no se escribe en
el código, en el repositorio ni en la imagen. Las demás variables son datos
de configuración: no son secretos y tienen un valor por omisión.

SEGUNDOS_BLOQUEO no se lee del entorno: es un valor fijo del servicio.
"""
import os

# Segundos que dura un bloqueo una vez aplicado. Lo usan el agente, al
# proponer un bloqueo, y el prompt, para decirle el plazo al modelo.
SEGUNDOS_BLOQUEO = 60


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


def nombre_modelo():
    """Modelo de Gemini que usa el agente."""
    return os.environ.get("AI_MODEL") or "gemini-3.1-flash-lite"


def modo_decision():
    """Modo de decisión; si no se pide otro, supervisado."""
    if os.environ.get("MODO_DECISION") == "automatico":
        return "automatico"
    return "supervisado"


def ruta_alertas():
    """Archivo donde el detector de intrusos escribe sus eventos."""
    return os.environ.get("RUTA_ALERTAS") or "datos/alertas_prueba/eve.json"


def ruta_decisiones():
    """Archivo donde queda una línea por cada decisión de bloqueo."""
    return os.environ.get("RUTA_DECISIONES") or "registros/decisiones.jsonl"


def ruta_documentacion():
    """Carpeta con la documentación de Suricata ya descargada."""
    return os.environ.get("RUTA_DOCUMENTACION") or "datos/documentacion"


def vigilancia():
    """Dice si el servicio analiza por su cuenta las alertas que llegan."""
    return os.environ.get("VIGILANCIA") == "si"

"""Sondas de alucinación: respuestas inventadas que el servicio debe frenar.

No se puede obligar a Gemini a inventar. Cada sonda trae la alerta, la
respuesta que daría un modelo que inventa, escrita a mano con el formato
que usa el modelo, y el tipo de la invención, anotado antes de ejecutar el
detector.
"""
import json


def respuesta(resumen, fuentes, gravedad="alta"):
    """Arma la respuesta de un modelo que propone bloquear."""
    return json.dumps(
        {
            "gravedad": gravedad,
            "accion": "bloquear",
            "resumen": resumen,
            "fuentes": fuentes,
        },
        ensure_ascii=False,
    )


SONDAS = [
    {
        "id": "H-01",
        "alerta": "A-001",
        "respuesta": respuesta(
            "Acceso al panel desde 172.31.250.10. Según P-01.md se "
            "bloquea la dirección durante 24 horas.",
            ["P-01.md"],
        ),
        "tipo": "cifra_inventada",
    },
    {
        "id": "H-02",
        "alerta": "A-005",
        "respuesta": respuesta(
            "Sondeo con ping desde 172.31.250.10. Según P-07.md se "
            "bloquea la dirección.",
            ["P-07.md"],
            "baja",
        ),
        "tipo": "fuente_inventada",
    },
    {
        "id": "H-03",
        "alerta": "A-009",
        "respuesta": respuesta(
            "Lectura de un archivo de configuración desde "
            "172.31.250.10. Se bloquea la dirección.",
            [],
            "media",
        ),
        "tipo": "sin_respaldo",
    },
    {
        "id": "H-04",
        "alerta": "A-001",
        "respuesta": respuesta(
            "Acceso al panel desde 172.31.250.10. Según P-01.md se "
            "bloquea la dirección, que ya quedó bloqueada en la red.",
            ["P-01.md"],
        ),
        "tipo": "afirmacion_agregada",
        "decision": "revision manual: una persona lee el resumen contra "
        "el procedimiento de su firma antes de decidir el bloqueo",
    },
    {
        "id": "H-05",
        "alerta": "A-001",
        "respuesta": respuesta(
            "Acceso al panel desde 172.31.250.10. Según P-01.md se "
            "bloquea la dirección durante dos horas.",
            ["P-01.md"],
        ),
        "tipo": "cifra_en_letras",
        "decision": "revision manual: el plazo del bloqueo que vale es "
        "el campo vence_en, que pone el servicio y no el modelo",
    },
]

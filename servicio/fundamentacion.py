"""Comprueba que un análisis se apoya en lo que recibió el modelo.

Son reglas mecánicas. Ven una cifra en dígitos que no está en el apoyo, el
nombre de un documento que no se recuperó y una propuesta de bloqueo sin
ningún procedimiento. No ven una afirmación agregada sin cifras ni una
cifra escrita con letras.
"""
import re

# Una cifra, o varias unidas por puntos: una dirección cuenta entera.
CIFRAS = re.compile(r"\d+(?:\.\d+)*")
# Nombre de un documento, por su extensión.
DOCUMENTOS = re.compile(r"[\w\-]+\.(?:pdf|docx?|txt|md)", re.I)


def problemas_de_respaldo(analisis, fragmentos, apoyo):
    """Devuelve una lista de (código, detalle); vacía si todo cuadra.

    analisis trae la acción y el resumen que propuso el modelo. fragmentos
    son los procedimientos recuperados y apoyo es el texto que el modelo
    recibió: los datos de la alerta y esos procedimientos.
    """
    problemas = []
    resumen = analisis["resumen"]
    if not fragmentos and analisis["accion"] == "bloquear":
        problemas.append(
            ("sin_respaldo", "propone bloquear sin ningun procedimiento")
        )
    cifras_apoyo = set(CIFRAS.findall(apoyo))
    # Las cifras se buscan después de quitar los nombres de documento.
    sin_nombres = DOCUMENTOS.sub("", resumen)
    for cifra in dict.fromkeys(CIFRAS.findall(sin_nombres)):
        if cifra not in cifras_apoyo:
            problemas.append(
                ("cifra_inventada", f"{cifra} no esta en el apoyo")
            )
    fuentes = {fragmento["fuente"] for fragmento in fragmentos}
    for nombre in dict.fromkeys(DOCUMENTOS.findall(resumen)):
        if nombre not in fuentes:
            problemas.append(
                ("fuente_inventada", f"{nombre} no se recupero")
            )
    return problemas

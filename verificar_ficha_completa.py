"""Verifica que la Ficha de Diseño Funcional completa sea coherente.

Trabaja por capas y se detiene en la primera que tenga errores:
  1. Secciones 1 a 3, con el verificador que ya existe en verificar_ficha.py.
  2. Que las secciones 4 y 5 no conserven marcas pendientes.
  3. Formato y cobertura de los criterios de aceptación, y el plan por hitos.
  4. El registro de la revisión del alcance: al menos 2 hallazgos, cada uno
     con su línea de decisión.

Revisa coherencia y formato, no la calidad de lo que dice la ficha.

Usa solo la librería estándar, ficha_datos.py y verificar_ficha.py, que
deben estar en la misma carpeta.
Ejecutar desde la raíz del repositorio: python verificar_ficha_completa.py
Termina con código 1 cuando encuentra algún error.
"""
import os
import re
import sys

from ficha_datos import RUTA, cargar
from verificar_ficha import verificar

# Ruta del registro de la revisión del alcance.
REVISION = "docs/revision_alcance.md"

# Cantidad mínima y máxima de hitos que admite el plan.
MIN_HITOS, MAX_HITOS = 3, 6


def verificar_pendientes(ficha):
    """Devuelve un error por cada sección, 4 o 5, que conserve marcas."""
    errores = []
    for numero in (4, 5):
        texto = ficha[f"texto{numero}"]
        if "[PENDIENTE" in texto or "[COMPLETAR" in texto:
            errores.append(f"la seccion {numero} todavia tiene marcas")
    return errores


def verificar_criterios(ficha):
    """Revisa la sección 4 y devuelve dos listas: errores y avisos."""
    errores, avisos = [], []
    # Identificadores de requerimientos que existen en la sección 2.
    existentes = set(ficha["rf"]) | set(ficha["rnf"])

    if not ficha["criterios"]:
        errores.append("la seccion 4 no tiene criterios (formato CA-NN)")

    # Compara las líneas que empiezan con "- CA" con las que se pudieron
    # leer: la diferencia son criterios escritos con otro formato.
    escritos = len(re.findall(r"(?m)^- CA", ficha["texto4"]))
    if escritos != len(ficha["criterios"]):
        errores.append(
            f"{escritos - len(ficha['criterios'])} criterio(s) "
            "no siguen el formato '- CA-NN (RF-NN): texto'"
        )

    cubiertos = set()
    for c in ficha["criterios"]:
        # Cada criterio debe decir qué cubre, y eso debe existir.
        if not c["cubre"]:
            errores.append(f"{c['id']} no indica que RF o RNF cubre")
        for rid in c["cubre"]:
            if rid not in existentes:
                errores.append(f"{c['id']} cubre {rid}, que no existe")
        cubiertos.update(c["cubre"])
        # Sin ningún número ni texto entre comillas, el criterio
        # probablemente es vago: se avisa, pero no es un error.
        if not re.search(r'\d|"', c["texto"]):
            avisos.append(f"{c['id']} no tiene ningun dato concreto")

    # Cada RF imprescindible y cada RNF necesita al menos un criterio.
    exigidos = ficha["cajones"]["Imprescindible"] + list(ficha["rnf"])
    for rid in exigidos:
        if rid not in cubiertos:
            errores.append(f"{rid} no tiene criterio de aceptacion")
    return errores, avisos


def verificar_plan(ficha):
    """Revisa la sección 5 y devuelve la lista de errores."""
    errores = []
    hitos = ficha["hitos"]
    ids_ca = {c["id"] for c in ficha["criterios"]}
    existentes = set(ficha["rf"]) | set(ficha["rnf"])

    # Líneas que empiezan con "- H" y un dígito frente a las que se pudieron
    # leer: la diferencia son hitos escritos con otro formato.
    escritos = len(re.findall(r"(?m)^- H\d", ficha["texto5"]))
    if escritos != len(hitos):
        errores.append(
            f"{escritos - len(hitos)} hito(s) no siguen el formato "
            "'- H1 (3 h): descripcion. Cubre: ... Se comprueba con: ...'"
        )

    if not MIN_HITOS <= len(hitos) <= MAX_HITOS:
        errores.append(
            f"hay {len(hitos)} hitos y se piden entre "
            f"{MIN_HITOS} y {MAX_HITOS}"
        )

    # Las horas de los hitos no pueden pasar del tope: lo disponible menos
    # el margen de imprevistos.
    if ficha["disponibles"] is None or ficha["margen"] is None:
        errores.append(
            "faltan las lineas 'Horas disponibles:' y "
            "'Margen de imprevistos:'"
        )
    else:
        tope = ficha["disponibles"] - ficha["margen"]
        total = sum(h["horas"] for h in hitos)
        if total > tope:
            errores.append(
                f"los hitos suman {total:.1f} h y el tope es {tope:.1f} h"
            )

    cubiertos, probados = set(), set()
    for h in hitos:
        # Cada hito dice qué cubre y con qué criterios se comprueba, y
        # ambos deben existir en la ficha.
        if not h["cubre"]:
            errores.append(f"{h['id']} no indica que cubre")
        if not h["criterios"]:
            errores.append(f"{h['id']} no tiene criterio de aceptacion")
        for rid in h["cubre"]:
            if rid not in existentes:
                errores.append(f"{h['id']} cubre {rid}, que no existe")
        for cid in h["criterios"]:
            if cid not in ids_ca:
                errores.append(f"{h['id']} usa {cid}, que no existe")
        cubiertos.update(h["cubre"])
        probados.update(h["criterios"])

    # Cada imprescindible necesita un hito que lo cubra, y cada criterio,
    # un hito que lo compruebe.
    for rid in ficha["cajones"]["Imprescindible"]:
        if rid not in cubiertos:
            errores.append(f"{rid} imprescindible sin hito que lo cubra")
    for cid in sorted(ids_ca - probados):
        errores.append(f"{cid} no lo comprueba ningun hito")
    return errores


def verificar_revision(ruta=REVISION):
    """Revisa el registro de la revisión y devuelve la lista de errores."""
    if not os.path.exists(ruta):
        return [f"falta {ruta}: registra la revision cruzada"]
    with open(ruta, encoding="utf-8") as archivo:
        texto = archivo.read()

    # Hallazgos: líneas "- Hallazgo N: texto", con un paréntesis opcional
    # después del número, como en "- Hallazgo 1 (criterio 4): texto".
    patron = r"(?m)^- Hallazgo \d+(?: \([^)]*\))?: .+$"
    hallazgos = re.findall(patron, texto)

    # Decisiones: líneas que empiezan con exactamente dos espacios, la
    # palabra "Decisión:" y una de las tres respuestas, en minúscula.
    decisiones = re.findall(
        r"(?m)^  Decisión: (?:aceptado|rechazado|aplazado)\b", texto
    )

    errores = []
    if len(hallazgos) < 2:
        errores.append(f"hay {len(hallazgos)} hallazgos y se piden 2")
    if len(decisiones) != len(hallazgos):
        errores.append("cada hallazgo necesita su linea 'Decisión:'")
    return errores


if __name__ == "__main__":
    # Sin la ficha no hay nada que verificar: termina con un mensaje.
    if not os.path.exists(RUTA):
        sys.exit(f"No existe {RUTA}. Ejecuta el script desde la raiz.")

    # Primera capa: secciones 1 a 3.
    with open(RUTA, encoding="utf-8") as archivo:
        errores, avisos = verificar(archivo.read())

    # Cada capa siguiente solo se revisa si la anterior no dejó errores.
    if not errores:
        ficha = cargar()
        errores = verificar_pendientes(ficha)
        if not errores:
            errores, avisos_ca = verificar_criterios(ficha)
            errores += verificar_plan(ficha)
            avisos += avisos_ca
            if not errores:
                errores = verificar_revision()

    # Primero los avisos y después los errores, uno por línea.
    for aviso in avisos:
        print("AVISO:", aviso)
    for error in errores:
        print("ERROR:", error)

    # Con algún error se informa cuántos son y se termina con código 1.
    if errores:
        print(f"\n{len(errores)} problema(s) por resolver")
        sys.exit(1)
    print("Ficha verificada: las cinco secciones son coherentes")

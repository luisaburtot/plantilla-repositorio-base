"""Verifica la forma de las secciones 1 a 3 de la Ficha de Diseño Funcional.

Lee docs/ficha_diseno_funcional.md y comprueba:
  - que estén las cinco secciones numeradas;
  - que las secciones 1 a 3 no conserven marcas [COMPLETAR];
  - que haya al menos 3 RF y 2 RNF con el formato "- RF-01: ..." y
    "- RNF-01: ...", y que cada RNF tenga algún número;
  - que cada RF esté en exactamente una de las tres líneas del alcance y que
    no haya más de 5 imprescindibles;
  - que la sección 3 nombre un diagrama dentro de docs/ y que ese archivo exista.

Además avisa si el problema de la sección 1 nombra la solución.
Revisa la forma de la ficha, no la calidad de lo que dice.

Usa solo la librería estándar.
Ejecutar desde la raíz del repositorio: python verificar_ficha.py
Termina con código 1 cuando encuentra algún error.
"""
import os
import re
import sys
import unicodedata

# Ruta de la ficha, relativa a la carpeta desde la que se ejecuta el script.
RUTA = "docs/ficha_diseno_funcional.md"

# Número de cada sección y la palabra que debe aparecer en su encabezado
# (se compara sin tildes y en minúsculas).
SECCIONES = {
    1: "problema",
    2: "requerimientos",
    3: "arquitectura",
    4: "criterios",
    5: "plan",
}

# Tope orientativo de requerimientos imprescindibles en el MVP.
MAX_IMPRESCINDIBLES = 5

# Palabras que nombran la solución: si aparecen en la sección 1 se avisa.
PALABRAS_SOLUCION = [
    "chatbot",
    "rag",
    "modelo",
    "inteligencia artificial",
    "llm",
]


def normalizar(texto):
    """Devuelve el texto sin tildes y en minúsculas."""
    # NFD separa cada letra de su tilde; la categoría "Mn" es la de esas
    # marcas sueltas, que se descartan al volver a unir el texto.
    sin_tildes = unicodedata.normalize("NFD", texto)
    return "".join(
        c for c in sin_tildes if unicodedata.category(c) != "Mn"
    ).lower()


def leer_secciones(texto):
    """Separa la ficha en secciones: {número: (encabezado, cuerpo)}."""
    secciones = {}
    # Corta el texto en cada línea que empieza con "## ". El primer trozo es
    # lo que hay antes de la sección 1 (el título) y se descarta con [1:].
    for bloque in re.split(r"(?m)^## ", texto)[1:]:
        # La primera línea del trozo es el encabezado; el resto, el cuerpo.
        encabezado, _, cuerpo = bloque.partition("\n")
        # Solo cuentan los encabezados que empiezan con un dígito y un punto.
        m = re.match(r"(\d)\.", encabezado.strip())
        if m:
            secciones[int(m.group(1))] = (
                normalizar(encabezado),
                cuerpo.strip(),
            )
    return secciones


def verificar(texto):
    """Aplica las comprobaciones y devuelve dos listas: errores y avisos."""
    errores, avisos = [], []
    secciones = leer_secciones(texto)

    # Las cinco secciones deben existir y llevar su palabra en el encabezado.
    for numero, clave in SECCIONES.items():
        if numero not in secciones or clave not in secciones[numero][0]:
            errores.append(f"falta la seccion {numero} ({clave})")

    # Las secciones 1 a 3 ya no pueden tener marcas sin reemplazar.
    for numero in (1, 2, 3):
        if numero in secciones and "[COMPLETAR" in secciones[numero][1]:
            errores.append(
                f"la seccion {numero} todavia tiene marcas [COMPLETAR]"
            )

    # Con secciones faltantes o marcas pendientes no tiene sentido seguir:
    # se devuelven esos errores y se corta aquí.
    if errores:
        return errores, avisos

    # Sección 1: busca cada palabra de la solución como palabra completa
    # (\b marca el borde de palabra), sobre el texto sin tildes.
    problema = normalizar(secciones[1][1])
    for palabra in PALABRAS_SOLUCION:
        if re.search(rf"\b{palabra}\b", problema):
            avisos.append(
                f"el problema menciona la solucion ('{palabra}')"
            )

    # Sección 2: recoge los requerimientos escritos con el formato exacto,
    # como diccionarios {identificador: texto}.
    req = secciones[2][1]
    rf = dict(re.findall(r"(?m)^- (RF-\d{2}): (.+)$", req))
    rnf = dict(re.findall(r"(?m)^- (RNF-\d{2}): (.+)$", req))
    if len(rf) < 3:
        errores.append(f"hay {len(rf)} RF y se piden al menos 3")
    if len(rnf) < 2:
        errores.append(f"hay {len(rnf)} RNF y se piden al menos 2")

    # Un RNF sin ningún dígito no se puede medir.
    for rid, texto_rnf in rnf.items():
        if not re.search(r"\d", texto_rnf):
            errores.append(
                f"{rid} no tiene ningun numero: no se puede comprobar"
            )

    # Alcance: de cada una de las tres líneas se extraen los RF que nombra.
    cajones = {}
    for nombre in ("Imprescindible", "Deseable", "Fuera de alcance"):
        m = re.search(rf"(?m)^{nombre}:\s*(.*)$", req)
        cajones[nombre] = (
            re.findall(r"RF-\d{2}", m.group(1)) if m else []
        )
        if not m:
            errores.append(f"falta la linea '{nombre}:' en el alcance")

    # El MVP necesita al menos un imprescindible y no más del tope.
    if not cajones["Imprescindible"]:
        errores.append("el MVP no tiene ningun RF imprescindible")
    n_imp = len(cajones["Imprescindible"])
    if n_imp > MAX_IMPRESCINDIBLES:
        errores.append(
            f"el MVP tiene {n_imp} imprescindibles "
            f"(maximo orientativo: {MAX_IMPRESCINDIBLES})"
        )

    # Junta los RF de las tres líneas en una sola lista.
    clasificados = [r for lista in cajones.values() for r in lista]

    # Todo RF nombrado en el alcance debe estar definido más arriba.
    for rid in clasificados:
        if rid not in rf:
            errores.append(
                f"{rid} aparece en el alcance pero no esta definido"
            )

    # Todo RF definido debe aparecer una sola vez en el alcance.
    for rid in rf:
        veces = clasificados.count(rid)
        if veces != 1:
            errores.append(
                f"{rid} debe estar en exactamente un cajon "
                f"(esta en {veces})"
            )

    # Sección 3: busca rutas de imagen dentro de docs/ y comprueba que cada
    # archivo exista en el disco.
    arquitectura = secciones[3][1]
    imagenes = re.findall(
        r"docs/[\w\-./]+\.(?:png|jpg|jpeg)", arquitectura
    )
    if not imagenes:
        errores.append(
            "la seccion 3 no referencia ningun diagrama en docs/"
        )
    for ruta in imagenes:
        if not os.path.exists(ruta):
            errores.append(
                f"el diagrama {ruta} no existe en el repositorio"
            )

    return errores, avisos


if __name__ == "__main__":
    # Sin el archivo no hay nada que verificar: termina con un mensaje.
    if not os.path.exists(RUTA):
        sys.exit(
            f"No existe {RUTA}. "
            "Ejecuta el script desde la raiz del repositorio."
        )

    with open(RUTA, encoding="utf-8") as archivo:
        errores, avisos = verificar(archivo.read())

    # Primero los avisos y después los errores, uno por línea.
    for aviso in avisos:
        print("AVISO:", aviso)
    for error in errores:
        print("ERROR:", error)

    # Con algún error se informa cuántos son y se termina con código 1.
    if errores:
        print(f"\n{len(errores)} problema(s) por resolver")
        sys.exit(1)
    print("Ficha verificada: secciones 1 a 3 completas")

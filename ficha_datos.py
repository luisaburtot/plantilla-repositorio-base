"""Lee la Ficha de Diseño Funcional y la devuelve como un diccionario.

La función cargar reúne en un diccionario lo que otros scripts necesitan
contar o comparar:
  - los requerimientos funcionales (rf) y no funcionales (rnf);
  - los tres cajones del alcance;
  - los criterios de aceptación de la sección 4, con lo que cubre cada uno;
  - las horas disponibles, el margen y los hitos de la sección 5.

Cada dato se extrae con una expresión regular que corresponde al formato
exacto de la ficha: una línea escrita de otra forma no se reconoce y no
aparece en el resultado.

Usa solo la librería estándar y la lectura de secciones que ofrece
verificar_ficha.py, que debe estar en la misma carpeta.
"""
import re

from verificar_ficha import RUTA, leer_secciones

# Un número con decimales opcionales, escritos con punto o con coma.
NUMERO = r"(\d+(?:[.,]\d+)?)"


def a_numero(texto):
    """Convierte "4,5" o "4.5" en el número 4.5."""
    return float(texto.replace(",", "."))


def cargar(ruta=RUTA):
    """Devuelve la ficha como diccionario."""
    with open(ruta, encoding="utf-8") as archivo:
        secciones = leer_secciones(archivo.read())

    # Cuerpo de la sección 2 y de las secciones 4 y 5; si la 4 o la 5 no
    # existen, quedan como texto vacío.
    req = secciones[2][1]
    cuerpo4 = secciones.get(4, ("", ""))[1]
    cuerpo5 = secciones.get(5, ("", ""))[1]

    ficha = {
        "rf": dict(re.findall(r"(?m)^- (RF-\d{2}): (.+)$", req)),
        "rnf": dict(re.findall(r"(?m)^- (RNF-\d{2}): (.+)$", req)),
        "cajones": {},
        "criterios": [],
        "hitos": [],
        "texto4": cuerpo4,
        "texto5": cuerpo5,
    }

    # Alcance: los RF que nombra cada una de las tres líneas.
    for nombre in ("Imprescindible", "Deseable", "Fuera de alcance"):
        m = re.search(rf"(?m)^{nombre}:\s*(.*)$", req)
        ficha["cajones"][nombre] = (
            re.findall(r"RF-\d{2}", m.group(1)) if m else []
        )

    # Criterios: líneas "- CA-01 (RF-01): texto". Del paréntesis se sacan
    # los requerimientos que cubre el criterio.
    patron_ca = r"(?m)^- (CA-\d{2}) \(([^)]*)\): (.+)$"
    for id_, cubre, texto in re.findall(patron_ca, cuerpo4):
        ficha["criterios"].append(
            {
                "id": id_,
                "cubre": re.findall(r"RNF?-\d{2}|RF-\d{2}", cubre),
                "texto": texto,
            }
        )

    # Las dos líneas con horas de la sección 5: lo disponible y el margen.
    # Si falta alguna, su valor queda en None.
    for clave, etiqueta in (
        ("disponibles", "Horas disponibles"),
        ("margen", "Margen de imprevistos"),
    ):
        m = re.search(rf"(?m)^{etiqueta}:\s*{NUMERO} h", cuerpo5)
        ficha[clave] = a_numero(m.group(1)) if m else None

    # Hitos: líneas con la forma
    # "- H1 (3 h): descripción. Cubre: ... Se comprueba con: ...".
    patron_h = rf"(?m)^- (H\d+) \({NUMERO} h\): (.+)$"
    for id_, horas, resto in re.findall(patron_h, cuerpo5):
        # De lo que sigue a "Cubre:" salen los requerimientos, y de lo que
        # sigue a "Se comprueba con:", los criterios.
        m = re.search(r"Cubre:(.*?)Se comprueba con:(.*)$", resto)
        ficha["hitos"].append(
            {
                "id": id_,
                "horas": a_numero(horas),
                "cubre": re.findall(r"RNF?-\d{2}|RF-\d{2}", m.group(1))
                if m
                else [],
                "criterios": re.findall(r"CA-\d{2}", m.group(2))
                if m
                else [],
            }
        )
    return ficha

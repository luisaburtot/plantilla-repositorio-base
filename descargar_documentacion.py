"""Descarga la documentación oficial de Suricata que consulta el analista.

Uso:
    python descargar_documentacion.py              # descarga y escribe
    python descargar_documentacion.py --comprobar  # dice si está al día

Se ejecuta desde la raíz del repositorio y necesita conexión a internet.

Lee las reglas del detector. De cada regla toma su número (sid) y sus
palabras clave, y baja del repositorio oficial de Suricata la sección que
explica cada palabra clave, en la versión que usa el laboratorio. Cada
sección queda en un archivo de texto, tal como está en el repositorio
oficial, y un índice dice qué textos corresponden a cada firma.

La carpeta de destino no se sube al repositorio: lo descargado es de
Suricata, no de este proyecto. Con --comprobar no descarga nada: revisa que
lo ya descargado corresponda a las reglas actuales.
"""
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from servicio import config

# Reglas del detector de las que salen las firmas y sus palabras clave.
REGLAS = Path("laboratorio/reglas/laboratorio.rules")

# Versión de Suricata cuya documentación se descarga. Es la etiqueta del
# repositorio oficial que corresponde al detector del laboratorio.
VERSION = "suricata-8.0.8"

# Repositorio oficial y dirección de la que se baja cada página.
REPOSITORIO = "https://github.com/OISF/suricata"
DESCARGA = (
    "https://raw.githubusercontent.com/OISF/suricata/"
    "{version}/doc/userguide/{pagina}"
)

# Palabra clave de una regla -> página de la documentación y título de la
# sección que la explica.
SECCIONES = {
    "flow": ("rules/flow-keywords.rst", "flow"),
    "http.uri": ("rules/http-keywords.rst", "http.uri"),
    "http.method": ("rules/http-keywords.rst", "http.method"),
    "content": ("rules/payload-keywords.rst", "content"),
    "nocase": ("rules/payload-keywords.rst", "nocase"),
    "distance": ("rules/payload-keywords.rst", "distance"),
    "itype": ("rules/header-keywords.rst", "itype"),
    "tcp.flags": ("rules/header-keywords.rst", "tcp.flags"),
    "threshold": ("rules/thresholding.rst", "threshold"),
    "priority": ("rules/meta.rst", "priority"),
}

# Secciones que valen para todas las firmas: cómo es la alerta que escribe
# Suricata.
GENERALES = {
    "alerta": ("output/eve/eve-json-format.rst", "Event type: Alert"),
}

# Caracteres con que la documentación subraya un título.
SUBRAYADOS = set("=-~^\"'#*+`:._")

# Nombre del índice dentro de la carpeta de destino.
INDICE = "indice.json"


class DescargaFallida(Exception):
    """No se pudo bajar una página o le falta la sección esperada."""


def separar(opciones):
    """Separa las opciones de una regla por punto y coma.

    Un punto y coma dentro de comillas, o precedido de una barra
    invertida, no separa.
    """
    partes, actual = [], ""
    entre_comillas = False
    escapado = False
    for caracter in opciones:
        if escapado:
            actual += caracter
            escapado = False
        elif caracter == "\\":
            actual += caracter
            escapado = True
        elif caracter == '"':
            actual += caracter
            entre_comillas = not entre_comillas
        elif caracter == ";" and not entre_comillas:
            partes.append(actual.strip())
            actual = ""
        else:
            actual += caracter
    if actual.strip():
        partes.append(actual.strip())
    return [parte for parte in partes if parte]


def leer_reglas(texto):
    """Devuelve las reglas de un archivo de reglas.

    De cada una entrega su número (sid), sus palabras clave en el orden en
    que aparecen y la línea completa. Los comentarios, las líneas vacías y
    las reglas sin número se saltan.
    """
    reglas = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "(" not in linea:
            continue
        # Las opciones van entre el primer paréntesis y el último.
        opciones = linea.partition("(")[2].rpartition(")")[0]
        sid = None
        palabras = []
        for opcion in separar(opciones):
            nombre, _, valor = opcion.partition(":")
            nombre = nombre.strip()
            if nombre == "sid" and valor.strip().isdigit():
                sid = int(valor.strip())
            if nombre not in palabras:
                palabras.append(nombre)
        if sid is not None:
            reglas.append({"sid": sid, "palabras": palabras, "regla": linea})
    return reglas


def titulos(lineas):
    """Devuelve los títulos de una página: (línea, subrayado, título).

    Un título es una línea de texto seguida de otra hecha de un solo
    carácter de subrayado, al menos tan larga como el título.
    """
    hallados = []
    for numero in range(1, len(lineas)):
        raya = lineas[numero].rstrip()
        titulo = lineas[numero - 1].rstrip()
        if (
            len(raya) >= 3
            and len(set(raya)) == 1
            and raya[0] in SUBRAYADOS
            and titulo
            and not titulo.startswith((" ", ".."))
            and len(set(titulo)) > 1
            and len(raya) >= len(titulo)
        ):
            hallados.append((numero - 1, raya[0], titulo.strip()))
    return hallados


def seccion(pagina, titulo):
    """Devuelve el texto de una sección de una página, o None si no está.

    La sección va desde su título hasta el siguiente título de su mismo
    nivel o de un nivel superior. El nivel de cada subrayado es el orden en
    que aparece por primera vez en la página.
    """
    lineas = pagina.splitlines()
    todos = titulos(lineas)
    niveles = []
    for _, subrayado, _ in todos:
        if subrayado not in niveles:
            niveles.append(subrayado)
    for posicion, (inicio, subrayado, nombre) in enumerate(todos):
        if nombre != titulo:
            continue
        fin = len(lineas)
        for linea, otro, _ in todos[posicion + 1:]:
            if niveles.index(otro) <= niveles.index(subrayado):
                fin = linea
                break
        return "\n".join(lineas[inicio:fin]).strip() + "\n"
    return None


def nombre_de(palabra):
    """Devuelve el nombre del archivo donde queda el texto de una palabra."""
    limpia = re.sub(r"[^a-z0-9]+", "-", palabra.lower()).strip("-")
    return f"suricata-{limpia}.txt"


def descargar(pagina):
    """Baja una página de la documentación y devuelve su texto."""
    direccion = DESCARGA.format(version=VERSION, pagina=pagina)
    try:
        with urllib.request.urlopen(direccion, timeout=30) as respuesta:
            return respuesta.read().decode("utf-8")
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise DescargaFallida(
            f"no se pudo descargar {direccion} ({type(error).__name__})"
        )


def armar(reglas, obtener, fecha):
    """Arma los textos y el índice a partir de las reglas.

    obtener es la función que entrega el texto de una página. Devuelve los
    archivos, como nombre -> texto, el índice y las palabras clave de las
    reglas que no tienen una sección asociada.
    """
    paginas = {}
    archivos = {}
    textos = []
    firmas = {}
    sin_seccion = []

    def agregar(palabra, pagina, titulo):
        """Deja el texto de una sección en archivos y devuelve su nombre."""
        nombre = nombre_de(palabra)
        if nombre in archivos:
            return nombre
        if pagina not in paginas:
            paginas[pagina] = obtener(pagina)
        texto = seccion(paginas[pagina], titulo)
        if texto is None:
            raise DescargaFallida(
                f'la pagina {pagina} no tiene la seccion "{titulo}"'
            )
        archivos[nombre] = texto
        textos.append(
            {
                "archivo": nombre,
                "palabra": palabra,
                "pagina": f"doc/userguide/{pagina}",
                "seccion": titulo,
                "caracteres": len(texto),
            }
        )
        return nombre

    for regla in reglas:
        nombres = []
        for palabra in regla["palabras"]:
            if palabra in SECCIONES:
                nombres.append(agregar(palabra, *SECCIONES[palabra]))
            elif palabra not in sin_seccion:
                sin_seccion.append(palabra)
        for palabra, (pagina, titulo) in GENERALES.items():
            nombres.append(agregar(palabra, pagina, titulo))
        firmas[str(regla["sid"])] = {
            "regla": regla["regla"],
            "textos": nombres,
        }
    indice = {
        "version": VERSION,
        "descargado": fecha,
        "origen": REPOSITORIO,
        "textos": textos,
        "firmas": firmas,
    }
    return archivos, indice, sin_seccion


def escribir(carpeta, archivos, indice):
    """Escribe los textos y el índice, y quita los textos que ya no van."""
    carpeta.mkdir(parents=True, exist_ok=True)
    for viejo in carpeta.glob("suricata-*.txt"):
        if viejo.name not in archivos:
            viejo.unlink()
    for nombre, texto in archivos.items():
        (carpeta / nombre).write_text(texto, encoding="utf-8")
    (carpeta / INDICE).write_text(
        json.dumps(indice, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def comprobar(carpeta, reglas):
    """Devuelve los problemas de lo descargado frente a las reglas."""
    ruta = carpeta / INDICE
    if not ruta.is_file():
        return ["no hay documentacion descargada"]
    try:
        indice = json.loads(ruta.read_text(encoding="utf-8"))
        firmas = indice["firmas"]
    except (ValueError, KeyError, TypeError):
        return [f"{ruta} no se puede leer"]
    problemas = []
    if indice.get("version") != VERSION:
        problemas.append(
            f"lo descargado es de {indice.get('version')} y se pide {VERSION}"
        )
    for regla in reglas:
        firma = firmas.get(str(regla["sid"]))
        if firma is None:
            problemas.append(f"falta la firma {regla['sid']}")
            continue
        if firma.get("regla") != regla["regla"]:
            problemas.append(f"la regla de la firma {regla['sid']} cambio")
        for nombre in firma.get("textos", []):
            if not (carpeta / nombre).is_file():
                problemas.append(f"falta el archivo {nombre}")
    return problemas


def main(argumentos):
    carpeta = Path(config.ruta_documentacion())
    if not REGLAS.is_file():
        print(f"No existe {REGLAS}: ejecuta el programa desde la raiz.")
        return 1
    reglas = leer_reglas(REGLAS.read_text(encoding="utf-8"))
    if "--comprobar" in argumentos:
        problemas = comprobar(carpeta, reglas)
        for problema in problemas:
            print(f"  {problema}")
        if problemas:
            print(f"{carpeta} no esta al dia: "
                  "ejecuta python descargar_documentacion.py")
            return 1
        print(f"{carpeta} esta al dia con las {len(reglas)} reglas")
        return 0
    print(f"version: {VERSION}")
    fecha = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        archivos, indice, sin_seccion = armar(reglas, descargar, fecha)
    except DescargaFallida as error:
        # Todo se baja antes de escribir: un fallo no deja nada a medias.
        print(f"{error}: no se escribio nada")
        return 1
    escribir(carpeta, archivos, indice)
    for texto in indice["textos"]:
        print(
            f"  {texto['archivo']}: seccion \"{texto['seccion']}\" de "
            f"{texto['pagina']}, {texto['caracteres']} caracteres"
        )
    for sid, firma in indice["firmas"].items():
        print(f"  firma {sid}: {len(firma['textos'])} textos")
    if sin_seccion:
        print("  palabras clave sin seccion asociada: "
              + ", ".join(sin_seccion))
    print(
        f"escrito {carpeta}: {len(archivos)} textos para "
        f"{len(indice['firmas'])} firmas"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Busca secretos donde no deben estar: archivos, git y la imagen.

Hace cinco comprobaciones: que ningún archivo del repositorio tenga un
valor con forma de secreto, que git ignore el archivo .env, que git no lo
siga, que .env.example exista sin valores secretos y que la imagen de
Docker no guarde ninguno. Cada hallazgo se muestra con el valor casi
entero oculto.

Uso: python buscar_secretos.py [imagen]
Sin el nombre de una imagen, la quinta comprobación se omite.
"""
import re
import subprocess
import sys
from pathlib import Path

# Forma de una clave de las API de Google: "AIza" y 35 caracteres más.
CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_\-]{35}")

# Nombre de una variable secreta: escrito en mayúsculas y con KEY, TOKEN,
# SECRET o PASSWORD en alguna parte. No puede empezar a mitad de otra palabra.
NOMBRE = (
    r"(?<![A-Za-z0-9_])"
    r"[A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*"
)
NOMBRE_SECRETO = re.compile(NOMBRE)

# Un valor: texto sin espacios ni comillas. Lo que empieza con "$" o con
# un acento grave es una referencia o un adorno del texto, y no cuenta.
VALOR = r"([^\s\"'$`][^\s\"']*)"

# Un nombre de secreto, un "=" y un valor, con comillas o sin ellas.
ASIGNACION = re.compile(NOMBRE + r"=[\"']?" + VALOR)

# Lo mismo para Python, donde el valor tiene que ir entre comillas.
ASIGNACION_PY = re.compile(NOMBRE + r"\s*=\s*[\"']" + VALOR + r"[\"']")

# Variables con nombre de secreto que son públicas. GPG_KEY es la huella
# con que la imagen oficial de Python comprueba su propia descarga.
PUBLICAS = ("GPG_KEY=",)

# Carpetas que no se revisan: las de git y del editor, los entornos
# virtuales, las cachés y las que el propio .gitignore deja fuera.
CARPETAS_IGNORADAS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".vscode",
    ".idea",
    "vectorstore",
    "logs",
}


def ocultar(valor):
    """Deja ver los tres primeros caracteres de un valor y tapa el resto."""
    return valor[:3] + "***"


def archivos():
    """Devuelve, en orden, los archivos que se revisan.

    Quedan fuera las carpetas ignoradas y el archivo .env, que es el
    lugar legítimo de los valores.
    """
    rutas = []
    for ruta in sorted(Path(".").rglob("*")):
        if CARPETAS_IGNORADAS.intersection(ruta.parts):
            continue
        if ruta.is_file() and ruta.name != ".env":
            rutas.append(ruta)
    return rutas


def buscar_en_archivos():
    """Devuelve un hallazgo por cada valor con forma de secreto."""
    hallazgos = []
    for ruta in archivos():
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
        for n, linea in enumerate(texto.splitlines(), start=1):
            # Claves con el formato de Google, estén donde estén.
            for m in CLAVE_GOOGLE.finditer(linea):
                hallazgos.append(f"{ruta}:{n} {ocultar(m.group())}")
            # Variables con nombre de secreto que tienen un valor.
            regla = (
                ASIGNACION_PY if ruta.suffix == ".py" else ASIGNACION
            )
            for m in regla.finditer(linea):
                valor = ocultar(m.group(1))
                hallazgos.append(f"{ruta}:{n} valor {valor}")
    return hallazgos


def git(*args):
    """Ejecuta git y devuelve su código de salida y lo que imprimió."""
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def archivos_limpios():
    """SEC-1: ningún archivo tiene un valor con forma de secreto."""
    hallazgos = buscar_en_archivos()
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos: {hallazgos[:3]}"
    return True, "ningun valor con forma de secreto"


def env_ignorado():
    """SEC-2: el .gitignore excluye el archivo .env."""
    codigo, _ = git("check-ignore", "-q", ".env")
    return codigo == 0, ".env figura en .gitignore"


def env_no_versionado():
    """SEC-3: git no sigue el archivo .env."""
    _, listado = git("ls-files", ".env")
    return listado == "", "git no sigue el archivo .env"


def ejemplo_sin_valores():
    """SEC-4: .env.example existe y sus secretos no tienen valor."""
    ruta = Path(".env.example")
    if not ruta.exists():
        return False, "no existe .env.example"
    con_valor = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        # Lo que va antes del "=" es el nombre; lo que sigue, el valor.
        nombre, _, valor = linea.partition("=")
        if NOMBRE_SECRETO.search(nombre) and valor.strip():
            con_valor.append(nombre)
    if con_valor:
        return False, f"secretos con valor: {con_valor}"
    return True, ".env.example existe y no trae secretos"


def imagen_limpia():
    """SEC-5: la imagen no guarda secretos en sus variables ni en su historial."""
    if len(sys.argv) < 2:
        return True, "sin imagen indicada: no se reviso"
    imagen = sys.argv[1]
    # Variables de entorno que la imagen declara.
    _, entorno = docker_salida(
        "image",
        "inspect",
        "-f",
        "{{range .Config.Env}}{{println .}}{{end}}",
        imagen,
    )
    # Instrucciones con que se construyó cada capa.
    _, historial = docker_salida(
        "history", "--no-trunc", "--format", "{{.CreatedBy}}", imagen
    )
    sospechosos = []
    for linea in (entorno + "\n" + historial).splitlines():
        m = ASIGNACION.search(linea)
        # Las variables públicas de la imagen base no cuentan.
        if m and not m.group().startswith(PUBLICAS):
            sospechosos.append(ocultar(m.group(1)))
    if sospechosos:
        return False, f"{imagen} guarda {len(sospechosos)} valores"
    return True, f"{imagen} no guarda valores de secretos"


def docker_salida(*args):
    """Ejecuta docker y devuelve su código de salida y lo que imprimió."""
    r = subprocess.run(
        ["docker", *args], capture_output=True, text=True
    )
    return r.returncode, r.stdout.strip()


# Cada comprobación: su identificador, lo que revisa y su función.
COMPROBACIONES = [
    ("SEC-1", "archivos sin secretos", archivos_limpios),
    ("SEC-2", ".env ignorado por git", env_ignorado),
    ("SEC-3", ".env fuera del repositorio", env_no_versionado),
    ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ("SEC-5", "imagen sin secretos", imagen_limpia),
]


def ejecutar():
    """Ejecuta las comprobaciones, imprime una línea por cada una y el total."""
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        ok, evidencia = prueba()
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    # El código de salida es 0 solo si se cumplen todas.
    sys.exit(0 if ejecutar() else 1)

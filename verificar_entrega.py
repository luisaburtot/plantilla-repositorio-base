"""Verifica que la entrega de la composición esté completa.

Hace siete comprobaciones sobre el conjunto: la composición (al menos dos
servicios, ninguna imagen con latest y una dependencia declarada), el
README (sus seis secciones, las variables de .env.example, los archivos
que nombra y los puertos publicados), el registro de la verificación
cruzada y la ausencia de secretos.

Uso: python verificar_entrega.py
Se ejecuta desde la raíz del repositorio.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

# Títulos que debe tener el README, tal como se escriben.
SECCIONES = (
    "Requisitos",
    "Configuración",
    "Cómo arrancar",
    "Cómo comprobar que funciona",
    "Cómo detener",
    "Problemas frecuentes",
)
# Criterios de la verificación cruzada: de VC-1 a VC-6.
CRITERIOS = [f"VC-{n}" for n in range(1, 7)]
# Resultados válidos de un criterio y decisiones válidas de un hallazgo.
ESTADOS = ("PASA", "FALLA")
DECISIONES = ("aceptado", "rechazado", "aplazado")
RUTA_REVISION = Path("docs/verificacion_cruzada.md")


def leer(ruta):
    """Devuelve el texto de un archivo, o None si no existe."""
    ruta = Path(ruta)
    return ruta.read_text(encoding="utf-8") if ruta.exists() else None


def seccion(texto, titulo):
    """Devuelve lo que hay bajo un título de segundo nivel, o vacío."""
    patron = rf"^## {re.escape(titulo)}\n(.*?)(?=^## |\Z)"
    m = re.search(patron, texto, re.MULTILINE | re.DOTALL)
    return m.group(1) if m else ""


def configuracion():
    """Devuelve la composición ya resuelta por Docker, o None si falla."""
    r = subprocess.run(
        ["docker", "compose", "config", "--format", "json"],
        capture_output=True,
        text=True,
    )
    return json.loads(r.stdout) if r.returncode == 0 else None


def composicion_valida():
    """ENT-1: dos servicios o más, sin latest y con un depends_on."""
    datos = configuracion()
    if datos is None:
        return False, "docker compose config no pudo leer compose.yaml"
    servicios = datos["services"]
    if len(servicios) < 2:
        return False, f"hay {len(servicios)} servicio(s) y se piden 2"
    con_latest = [
        n
        for n, s in servicios.items()
        if s.get("image", "").endswith(":latest")
    ]
    if con_latest:
        return False, f"imagen con latest en: {con_latest}"
    dependencias = [
        n for n, s in servicios.items() if "depends_on" in s
    ]
    if not dependencias:
        return False, "ningun servicio declara depends_on"
    return True, f"servicios {sorted(servicios)} con depends_on"


def readme_con_secciones():
    """ENT-2: el README tiene las seis secciones con su título exacto."""
    texto = leer("README.md")
    if texto is None:
        return False, "no existe README.md"
    titulos = re.findall(r"^## (.+)$", texto, re.MULTILINE)
    faltan = [s for s in SECCIONES if s not in titulos]
    if faltan:
        return False, f"faltan secciones: {faltan}"
    return True, f"las {len(SECCIONES)} secciones estan"


def variables_documentadas():
    """ENT-3: cada variable de .env.example aparece en el README."""
    ejemplo, readme = leer(".env.example"), leer("README.md")
    if ejemplo is None or readme is None:
        return False, "falta .env.example o README.md"
    nombres = re.findall(r"^([A-Z][A-Z0-9_]*)=", ejemplo, re.MULTILINE)
    sin_doc = [n for n in nombres if n not in readme]
    if sin_doc:
        return False, f"variables sin explicar en el README: {sin_doc}"
    return True, f"el README explica {nombres}"


def archivos_existentes():
    """ENT-4: cada archivo que el README nombra existe."""
    readme = leer("README.md")
    if readme is None:
        return False, "no existe README.md"
    # Un nombre de archivo: letras, puntos, guiones y barras, terminado en
    # una extensión de las que usa el repositorio.
    patron = (
        r"(?<![\w./-])"
        r"[\w./-]+\.(?:py|md|yaml|yml|txt|example)"
        r"(?![\w-])"
    )
    citados = sorted(set(re.findall(patron, readme)))
    faltan = [a for a in citados if not Path(a).exists()]
    if faltan:
        return False, f"el README cita archivos que no existen: {faltan}"
    return True, f"existen los {len(citados)} archivos que cita"


def puertos_documentados():
    """ENT-5: cada puerto publicado está en la sección Cómo arrancar."""
    datos, readme = configuracion(), leer("README.md")
    if datos is None or readme is None:
        return False, "falta compose.yaml o README.md"
    # Puertos que los servicios publican en el equipo.
    publicados = sorted(
        {
            str(p["published"])
            for s in datos["services"].values()
            for p in s.get("ports", [])
            if "published" in p
        }
    )
    # Cada uno debe estar escrito en una dirección: dos puntos y el número.
    arranque = seccion(readme, "Cómo arrancar")
    sin_doc = [p for p in publicados if f":{p}" not in arranque]
    if sin_doc:
        return False, f"puertos sin documentar: {sin_doc}"
    return True, f"el README documenta los puertos {publicados}"


def revision_valida():
    """ENT-6: el registro de la verificación cruzada cumple su formato."""
    texto = leer(RUTA_REVISION)
    if texto is None:
        return False, f"no existe {RUTA_REVISION}"
    errores = []
    # Los tres datos de la cabecera, cada uno en su línea.
    for campo in ("Revisor", "Repositorio revisado", "Fecha"):
        if not re.search(rf"^{campo}: .+$", texto, re.MULTILINE):
            errores.append(f"falta '{campo}:'")
    if "Se siguió únicamente: README.md" not in texto:
        errores.append("falta 'Se siguió únicamente: README.md'")
    # Una línea por criterio: "- VC-n (nombre): PASA - evidencia".
    estados = {}
    for c in CRITERIOS:
        m = re.search(rf"^- {c} \([^)]*\): (\w+) - .+$", texto, re.M)
        if not m or m.group(1) not in ESTADOS:
            errores.append(f"{c} sin resultado PASA o FALLA")
        else:
            estados[c] = m.group(1)
    # Cada hallazgo cita un criterio y lleva su decisión en la línea
    # siguiente, con dos espacios de sangría.
    hallazgos = re.findall(
        r"^- Hallazgo \d+ \((VC-\d)\): .+\n  Decisión: (\w+) - .+$",
        texto,
        re.MULTILINE,
    )
    for _, decision in hallazgos:
        if decision not in DECISIONES:
            errores.append(f"decision invalida: {decision}")
    # Un criterio en FALLA necesita al menos un hallazgo que lo cite.
    citados = {c for c, _ in hallazgos}
    for c, estado in estados.items():
        if estado == "FALLA" and c not in citados:
            errores.append(f"{c} falla y no tiene hallazgo")
    # Una revisión sin hallazgos tiene que decirlo expresamente.
    if "Sin hallazgos" not in texto and not hallazgos:
        errores.append("sin hallazgos ni la frase 'Sin hallazgos'")
    if errores:
        return False, "; ".join(errores)
    return (
        True,
        f"{len(estados)} criterios y {len(hallazgos)} hallazgos",
    )


def sin_secretos():
    """ENT-7: buscar_secretos.py termina con todas sus comprobaciones."""
    r = subprocess.run(
        [sys.executable, "buscar_secretos.py"],
        capture_output=True,
        text=True,
    )
    ultima = r.stdout.strip().splitlines()[-1] if r.stdout else ""
    return r.returncode == 0, ultima or "buscar_secretos.py fallo"


# Cada comprobación: su identificador, lo que revisa y su función.
COMPROBACIONES = [
    ("ENT-1", "composicion con dos servicios", composicion_valida),
    ("ENT-2", "README con las secciones", readme_con_secciones),
    ("ENT-3", "variables explicadas", variables_documentadas),
    ("ENT-4", "archivos citados existen", archivos_existentes),
    ("ENT-5", "puertos documentados", puertos_documentados),
    ("ENT-6", "verificacion cruzada registrada", revision_valida),
    ("ENT-7", "sin secretos", sin_secretos),
]


def ejecutar():
    """Ejecuta las comprobaciones, imprime una línea por cada una y el total."""
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok, evidencia = False, f"error: {error!r}"
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    # El código de salida es 0 solo si se cumplen todas.
    sys.exit(0 if ejecutar() else 1)

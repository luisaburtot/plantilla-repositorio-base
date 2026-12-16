"""Comprueba que el plan de pruebas parciales y sus archivos cumplen las reglas.

Lee el plan de docs/pruebas_parciales.md y hace cinco comprobaciones sobre
los archivos de pruebas que el plan declara: que el plan esté completo, que
cada archivo tenga tres pruebas o más y una de contrato, que las pruebas no
usen red, Docker ni el entorno real, que pasen, y que cada defecto anotado
haya sido detectado.

Uso: python verificar_parciales.py
Se ejecuta desde la raíz del repositorio.
"""
import re
import subprocess
import sys
from pathlib import Path

PLAN = Path("docs/pruebas_parciales.md")
# Columnas de la tabla del plan, en orden.
COLUMNAS = [
    "Componente",
    "Entrada",
    "Salida",
    "Doble",
    "Archivo",
    "Defecto introducido",
    "Detectado",
]
MINIMO_COMPONENTES = 4
MINIMO_PRUEBAS = 3
# Lo que una prueba parcial no puede contener, con el motivo de cada patrón.
PROHIBIDO = {
    r"^\s*(?:import|from)\s+(?:httpx|requests|socket|urllib|subprocess)"
    r"\b": "usa red o procesos",
    r"^\s*(?:import|from)\s+docker\b": "usa Docker",
    r"\bTestClient\b": "usa el cliente HTTP de FastAPI",
    r"\bservicio\.main\b|from servicio import .*\bmain\b": (
        "importa la aplicacion"
    ),
    r"\bos\.environ\b|\bos\.getenv\b|dotenv": (
        "lee el entorno real (usa monkeypatch)"
    ),
}


def filas_del_plan():
    """Devuelve las filas de la tabla del plan, una por componente."""
    if not PLAN.exists():
        return None
    filas = []
    for linea in PLAN.read_text(encoding="utf-8").splitlines():
        if not linea.startswith("|"):
            continue
        celdas = [
            c.strip() for c in linea.strip().strip("|").split("|")
        ]
        # Se saltan el encabezado y la línea de guiones que lo separa.
        if celdas[0] == "Componente" or set(celdas[0]) <= set("-: "):
            continue
        if len(celdas) == len(COLUMNAS):
            filas.append(dict(zip(COLUMNAS, celdas)))
    return filas


def plan_completo():
    """PAR-1: hay componentes suficientes, con sus columnas y archivos."""
    filas = filas_del_plan()
    if filas is None:
        return False, f"no existe {PLAN}"
    if len(filas) < MINIMO_COMPONENTES:
        return False, (
            f"hay {len(filas)} componente(s) y se piden "
            f"{MINIMO_COMPONENTES}"
        )
    problemas = []
    for f in filas:
        vacias = [c for c in COLUMNAS[:5] if not f[c]]
        if vacias:
            problemas.append(f"{f['Componente']}: vacio {vacias}")
        elif not Path(f["Archivo"]).exists():
            problemas.append(
                f"{f['Componente']}: no existe {f['Archivo']}"
            )
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(filas)} componentes con sus archivos"


def archivos_del_plan():
    """Devuelve la ruta del archivo de pruebas de cada fila del plan."""
    return [Path(f["Archivo"]) for f in (filas_del_plan() or [])]


def pruebas_suficientes():
    """PAR-2: cada archivo tiene tres pruebas o más y una de contrato."""
    archivos = archivos_del_plan()
    if not archivos:
        return False, "el plan no tiene archivos"
    problemas = []
    for a in archivos:
        if not a.exists():
            continue
        texto = a.read_text(encoding="utf-8")
        pruebas = re.findall(r"^def (test_\w+)", texto, re.MULTILINE)
        if len(pruebas) < MINIMO_PRUEBAS:
            problemas.append(f"{a.name}: {len(pruebas)} prueba(s)")
        elif not any(p.startswith("test_contrato") for p in pruebas):
            problemas.append(f"{a.name}: sin test_contrato")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(archivos)} archivos con 3+ pruebas y contrato"


def pruebas_aisladas():
    """PAR-3: ninguna línea de las pruebas usa lo prohibido."""
    archivos = archivos_del_plan()
    if not archivos:
        return False, "el plan no tiene archivos"
    problemas = []
    for a in archivos:
        if not a.exists():
            continue
        for n, linea in enumerate(
            a.read_text(encoding="utf-8").splitlines(), 1
        ):
            for patron, motivo in PROHIBIDO.items():
                if re.search(patron, linea):
                    problemas.append(f"{a.name}:{n} {motivo}")
    if problemas:
        return False, "; ".join(problemas)
    return True, "sin red, sin Docker, sin entorno real"


def pruebas_pasan():
    """PAR-4: pytest pasa en cada archivo del plan, uno por uno."""
    archivos = archivos_del_plan()
    if not archivos:
        return False, "el plan no tiene archivos"
    problemas, total = [], 0
    for a in archivos:
        if not a.exists():
            continue
        r = subprocess.run(
            [sys.executable, "-m", "pytest", str(a), "-q", "--tb=no"],
            capture_output=True,
            text=True,
        )
        # La última línea de pytest es el resumen: "5 passed in 0.01s".
        resumen = (r.stdout.strip().splitlines() or [""])[-1]
        pasan = re.search(r"(\d+) passed", resumen)
        total += int(pasan.group(1)) if pasan else 0
        if r.returncode != 0:
            problemas.append(f"{a.name}: {resumen}")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"pasan {total} pruebas"


def defectos_detectados():
    """PAR-5: cada fila tiene su defecto anotado y dice que se detectó."""
    filas = filas_del_plan() or []
    problemas = []
    for f in filas:
        if not f["Defecto introducido"]:
            problemas.append(f"{f['Componente']}: sin defecto anotado")
        elif f["Detectado"].lower() not in ("si", "sí"):
            problemas.append(
                f"{f['Componente']}: Detectado = {f['Detectado']!r}"
            )
    if not filas:
        return False, "el plan no tiene filas"
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(filas)} defectos detectados"


# Identificador, descripción y función de cada comprobación.
COMPROBACIONES = [
    ("PAR-1", "plan con sus componentes y archivos", plan_completo),
    ("PAR-2", "3+ pruebas y una de contrato", pruebas_suficientes),
    ("PAR-3", "pruebas aisladas", pruebas_aisladas),
    ("PAR-4", "las pruebas pasan", pruebas_pasan),
    ("PAR-5", "cada defecto fue detectado", defectos_detectados),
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

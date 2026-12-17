"""Genera docs/registro_ejecucion.md con la evidencia de una corrida.

Uso:
    python registrar_ejecucion.py

Escribe solo la zona automatica (entre AUTO:INICIO y AUTO:FIN).
Lo que escribas fuera de esa zona se conserva.

Se ejecuta desde la raíz del repositorio, con la solución levantada. No
escribe si la solución no responde o si el texto tiene forma de secreto.
Los escenarios y las pruebas que consultan a Gemini necesitan su clave.
"""

import datetime
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import httpx2

import ejecutar_escenarios as ee
from buscar_secretos import ASIGNACION, CLAVE_GOOGLE
from escenarios import ESCENARIOS

REGISTRO = Path("docs/registro_ejecucion.md")
BITACORA = Path("docs/bitacora_ajustes.md")
# Marcas que delimitan la zona que el script reescribe.
INICIO = "<!-- AUTO:INICIO -->"
FIN = "<!-- AUTO:FIN -->"

# Piezas que participan en una ejecución, con su modo ("real", "simulado"
# o "respaldo") y un detalle. Se declaran a mano. El modelo no va aquí: se
# le pregunta a la API.
COMPONENTES = [
    (
        "Interfaz web",
        "real",
        "contenedor analista-alertas/interfaz",
    ),
    ("API", "real", "contenedor analista-alertas/api"),
    (
        "Alertas",
        "real",
        "las 10 que Suricata escribió en el laboratorio "
        "(datos/alertas_prueba/eve.json)",
    ),
    (
        "Recuperación",
        "real",
        "procedimientos de datos/procedimientos, por firma",
    ),
    (
        "Detector en vivo y bloqueador",
        "no participa",
        "solo se levantan con laboratorio/compose.yaml",
    ),
]

# Secciones que escribe una persona; el script las deja para completar.
PARTE_MANUAL = """## Qué se observó

[COMPLETAR] Lo que viste al ejecutar y que las cifras no dicen.

## Qué no se probó

[COMPLETAR] Lo que esta ejecución no demuestra, en una o dos frases.

## Siguiente paso

[COMPLETAR] Una sola acción concreta para la próxima iteración.
"""


def comando(*args):
    """Ejecuta un programa y devuelve su código y lo que imprimió."""
    r = subprocess.run(args, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def commit_del_codigo():
    """Devuelve el hash corto del commit y si hay cambios sin confirmar."""
    codigo, hash_corto = comando(
        "git", "rev-parse", "--short", "HEAD"
    )
    if codigo != 0:
        return "sin repositorio git"
    # El propio registro no cuenta como cambio: se reescribe cada vez.
    _, cambios = comando(
        "git", "status", "--porcelain", "--", ".", f":!{REGISTRO}"
    )
    estado = (
        "con cambios sin confirmar" if cambios else "sin cambios"
    )
    return f"{hash_corto} ({estado})"


def imagenes():
    """Devuelve las imágenes de la composición en marcha y su salud."""
    _, texto = comando(
        "docker", "compose", "ps", "--format", "json"
    )
    filas = [json.loads(ln) for ln in texto.splitlines() if ln]
    return ", ".join(
        f"{f['Image']} ({f['Health'] or f['State']})" for f in filas
    )


def pruebas():
    """Ejecuta pytest y devuelve cuántas pruebas pasan y cuántas fallan."""
    _, texto = comando(sys.executable, "-m", "pytest", "-q")
    pasan = re.search(r"(\d+) passed", texto)
    fallan = re.search(r"(\d+) failed", texto)
    return (
        int(pasan.group(1)) if pasan else 0,
        int(fallan.group(1)) if fallan else 0,
    )


def iteraciones():
    """Cuenta las filas de la bitácora y cuántas se conservaron."""
    if not BITACORA.exists():
        return 0, 0
    filas = [
        ln
        for ln in BITACORA.read_text(encoding="utf-8").splitlines()
        if ln.startswith("| ") and ln[2].isdigit()
    ]
    conservadas = sum(1 for ln in filas if "| conservar |" in ln)
    return len(filas), conservadas


def modelo_activo():
    """Pregunta a la API que modelo atiende: no lo declara el script."""
    try:
        datos = httpx2.get(
            ee.DESTINOS["api"] + "/salud", timeout=5
        ).json()
    except (httpx2.HTTPError, ValueError):
        return "desconocido"
    return datos.get("modelo_activo", "desconocido")


def fila_del_modelo(activo):
    """Arma la fila del modelo con lo que respondió la API."""
    if activo == "desconocido":
        return ("Modelo", "desconocido", "no se pudo consultar a la API")
    if activo == "ninguno":
        return ("Modelo", "ninguno", "sin clave: la API no puede analizar")
    return (
        "Modelo",
        "real",
        f"Gemini ({activo}), consultado por la API en cada análisis",
    )


def zona_automatica():
    """Arma el texto de la zona automática con los hechos de la corrida."""
    # Los escenarios se ejecutan ahora, por la interfaz.
    resultados = ee.correr("interfaz")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    pasan, fallan = pruebas()
    hechas, conservadas = iteraciones()
    ahora = datetime.datetime.now(datetime.timezone.utc)
    lineas = [
        "## Ejecución",
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Fecha (UTC) | {ahora:%Y-%m-%d %H:%M:%S} |",
        f"| Commit del código | {commit_del_codigo()} |",
        f"| Python | {platform.python_version()} |",
        f"| Imágenes | {imagenes()} |",
        "",
        "## Componentes",
        "",
        "| Componente | Modo | Detalle |",
        "|---|---|---|",
    ]
    # La fila del modelo va al final, con lo que respondió la API.
    filas = COMPONENTES + [fila_del_modelo(modelo_activo())]
    lineas += [f"| {c} | {m} | {d} |" for c, m, d in filas]
    lineas += [
        "",
        "## Resultados",
        "",
        f"- Escenarios: {cumplidos} de {len(resultados)} cumplidos "
        "(por la interfaz).",
        f"- Pruebas automáticas: {pasan} pasan, {fallan} fallan.",
        f"- Ajustes: {hechas} iteraciones, {conservadas} conservadas "
        "(ver docs/bitacora_ajustes.md).",
        "",
        "| Escenario | Categoría | Resultado |",
        "|---|---|---|",
    ]
    for r in resultados:
        veredicto = (
            "pasa" if not r["motivos"] else "; ".join(r["motivos"])
        )
        lineas.append(
            f"| {r['id']} | {r['categoria']} | {veredicto} |"
        )
    return "\n".join(lineas)


def con_forma_de_secreto(texto):
    """Dice si el texto trae algo con forma de clave o de asignación."""
    return bool(
        CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto)
    )


def armar(zona, previo):
    """Devuelve el registro completo, conservando lo escrito a mano."""
    # Si ya existe con sus marcas, solo cambia lo que hay entre ellas.
    if previo and INICIO in previo and FIN in previo:
        antes, _, resto = previo.partition(INICIO)
        _, _, despues = resto.partition(FIN)
        return f"{antes}{INICIO}\n{zona}\n{FIN}{despues}"
    return (
        "# Registro de ejecución\n\n"
        f"{INICIO}\n{zona}\n{FIN}\n\n{PARTE_MANUAL}"
    )


def main():
    try:
        httpx2.get(ee.DESTINOS["interfaz"] + "/salud", timeout=5)
    except httpx2.HTTPError:
        print(
            "La solución no responde: ejecuta docker compose up -d"
        )
        return 1
    zona = zona_automatica()
    previo = (
        REGISTRO.read_text(encoding="utf-8")
        if REGISTRO.exists()
        else ""
    )
    texto = armar(zona, previo)
    if con_forma_de_secreto(texto):
        print("El registro tiene forma de secreto: no se escribio.")
        return 1
    REGISTRO.write_text(texto, encoding="utf-8")
    print(f"Registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

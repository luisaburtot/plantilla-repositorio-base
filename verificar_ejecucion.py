"""Verifica la ejecucion de extremo a extremo y su bitacora.

Hace cinco comprobaciones: la forma del conjunto de escenarios, la bitácora
de ajustes, que la interfaz y la API respondan, que los escenarios se
cumplan por la interfaz, y que dos corridas den lo mismo y coincidan con la
última cifra conservada de la bitácora. Si la solución no responde, se
detiene ahí.

Uso: python verificar_ejecucion.py
Se ejecuta desde la raíz del repositorio, con la solución levantada.
"""

import re
import sys
from pathlib import Path

import httpx2

import ejecutar_escenarios as ee
from escenarios import ESCENARIOS

BITACORA = Path("docs/bitacora_ajustes.md")
# Columnas de la tabla de la bitácora, en orden.
COLUMNAS = [
    "Iteración",
    "Qué falló",
    "Palanca",
    "Cambio",
    "Antes",
    "Después",
    "Decisión",
]
MINIMO_ESCENARIOS = 10
MINIMO_CATEGORIAS = 4
MINIMO_ITERACIONES = 2
# Categorías que el conjunto de escenarios tiene que incluir.
OBLIGATORIAS = ("fuera de alcance", "error esperado", "control")
# Forma de una cifra de la bitácora: "9 de 12".
CIFRA = re.compile(r"(\d+) de (\d+)")


def escenarios_completos():
    """EJE-1: cantidad, identificadores únicos y categorías pedidas."""
    ids = [e["id"] for e in ESCENARIOS]
    categorias = {e["categoria"] for e in ESCENARIOS}
    problemas = []
    if len(ESCENARIOS) < MINIMO_ESCENARIOS:
        problemas.append(
            f"hay {len(ESCENARIOS)} escenarios y se piden "
            f"{MINIMO_ESCENARIOS}"
        )
    if len(set(ids)) != len(ids):
        problemas.append("hay identificadores repetidos")
    if len(categorias) < MINIMO_CATEGORIAS:
        problemas.append(
            f"hay {len(categorias)} categorias y se piden "
            f"{MINIMO_CATEGORIAS}"
        )
    faltan = [c for c in OBLIGATORIAS if c not in categorias]
    if faltan:
        problemas.append(f"faltan las categorias {faltan}")
    if problemas:
        return False, "; ".join(problemas)
    return True, (
        f"{len(ESCENARIOS)} escenarios en {len(categorias)} categorias"
    )


def filas_de_la_bitacora():
    """Devuelve las filas de la tabla de la bitácora, una por iteración."""
    if not BITACORA.exists():
        return None
    filas = []
    for linea in BITACORA.read_text(encoding="utf-8").splitlines():
        if not linea.startswith("|"):
            continue
        celdas = [
            c.strip() for c in linea.strip().strip("|").split("|")
        ]
        # Se saltan el encabezado y la línea de guiones que lo separa.
        if celdas[0] == "Iteración" or set(celdas[0]) <= set("-: "):
            continue
        if len(celdas) == len(COLUMNAS):
            filas.append(dict(zip(COLUMNAS, celdas)))
    return filas


def bitacora_completa():
    """EJE-2: iteraciones suficientes, bien escritas y con una mejora."""
    filas = filas_de_la_bitacora()
    if filas is None:
        return False, f"no existe {BITACORA}"
    if len(filas) < MINIMO_ITERACIONES:
        return False, (
            f"hay {len(filas)} iteracion(es) y se piden "
            f"{MINIMO_ITERACIONES}"
        )
    problemas, mejoras = [], 0
    for f in filas:
        vacias = [c for c in COLUMNAS if not f[c]]
        antes, despues = CIFRA.search(f["Antes"]), CIFRA.search(
            f["Después"]
        )
        if vacias:
            problemas.append(
                f"iteracion {f['Iteración']}: vacio {vacias}"
            )
        elif not (antes and despues):
            problemas.append(
                f"iteracion {f['Iteración']}: Antes y Después se "
                'escriben como "9 de 12"'
            )
        elif f["Decisión"].lower() not in (
            "conservar",
            "descartar",
        ):
            problemas.append(
                f"iteracion {f['Iteración']}: Decisión debe ser "
                "conservar o descartar"
            )
        elif f["Decisión"].lower() == "conservar" and int(
            despues.group(1)
        ) > int(antes.group(1)):
            # Iteración conservada cuya cifra subió.
            mejoras += 1
    if not problemas and mejoras == 0:
        problemas.append(
            "ninguna iteracion conservada mejoró el resultado"
        )
    if problemas:
        return False, "; ".join(problemas)
    return (
        True,
        f"{len(filas)} iteraciones, {mejoras} con mejora conservada",
    )


def solucion_responde():
    """EJE-3: la interfaz y la API responden 200 en /salud."""
    problemas = []
    for nombre, base in ee.DESTINOS.items():
        try:
            r = httpx2.get(base + "/salud", timeout=5)
            if r.status_code != 200:
                problemas.append(
                    f"{nombre}: estado {r.status_code}"
                )
        except httpx2.HTTPError:
            problemas.append(f"{nombre}: no responde")
    if problemas:
        return (
            False,
            "; ".join(problemas) + " (docker compose up -d)",
        )
    return True, "la interfaz y la API responden en /salud"


def escenarios_cumplen():
    """EJE-4: todos los escenarios se cumplen por la interfaz."""
    resultados = ee.correr()
    fallan = [r["id"] for r in resultados if r["motivos"]]
    total = len(resultados)
    if fallan:
        return (
            False,
            f"{total - len(fallan)} de {total}; fallan {fallan}",
        )
    return True, f"{total} de {total} escenarios cumplidos"


def repetible_y_coherente():
    """EJE-5: dos corridas iguales y la cifra que anota la bitácora."""
    primera, segunda = ee.correr(), ee.correr()
    if ee.firma(primera) != ee.firma(segunda):
        return False, "dos corridas dieron resultados distintos"
    cumplidos = sum(1 for r in primera if not r["motivos"])
    conservadas = [
        f
        for f in filas_de_la_bitacora() or []
        if f["Decisión"].lower() == "conservar"
    ]
    # La cifra "Después" de la última iteración conservada.
    cifra = (
        CIFRA.search(conservadas[-1]["Después"])
        if conservadas
        else None
    )
    if not cifra:
        return (
            False,
            "la bitácora no tiene una iteración conservada",
        )
    anotado = (int(cifra.group(1)), int(cifra.group(2)))
    real = (cumplidos, len(primera))
    if anotado != real:
        return False, (
            f"la bitácora dice {anotado[0]} de {anotado[1]} y la "
            f"corrida da {real[0]} de {real[1]}"
        )
    return (
        True,
        f"dos corridas iguales; {real[0]} de {real[1]} como en la bitácora",
    )


# Identificador, descripción y función de cada comprobación.
COMPROBACIONES = [
    ("EJE-1", "escenarios completos", escenarios_completos),
    ("EJE-2", "bitácora de ajustes", bitacora_completa),
    ("EJE-3", "la solución responde", solucion_responde),
    ("EJE-4", "los escenarios se cumplen", escenarios_cumplen),
    (
        "EJE-5",
        "repetible y coherente con la bitácora",
        repetible_y_coherente,
    ),
]


def ejecutar():
    """Ejecuta las comprobaciones e imprime una línea por cada una."""
    cumplidas = 0
    for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok, evidencia = False, f"error: {error!r}"
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
        # Sin la solución en marcha, las dos últimas no tienen sentido.
        if id_ == "EJE-3" and not ok:
            break
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    # El código de salida es 0 solo si se cumplen todas.
    sys.exit(0 if ejecutar() else 1)

"""Verifica la composición de la solución de principio a fin.

Hace siete comprobaciones: que compose.yaml sea válido, que los servicios
arranquen, que todos queden sanos, que la API responda, que la interfaz
alcance a la API, que la tabla de casos pase contra la API publicada y que
apagar no deje contenedores. Al terminar apaga la composición, pase lo que
pase.

Los análisis los hace el agente con Gemini: la API necesita la clave del
archivo .env y conexión a internet.

Uso: python verificar_stack.py
Se ejecuta desde la raíz del repositorio, con los puertos 8000 y 8080 libres.
"""
import json
import subprocess
import sys

import httpx2

from casos import CASOS, ejecutar_caso

# Direcciones que publica compose.yaml en este equipo.
API = "http://127.0.0.1:8000"
INTERFAZ = "http://127.0.0.1:8080"

# Alerta de prueba que se pide analizar por la interfaz.
ALERTA = "A-001"

# Segundos que se espera una respuesta que incluye una consulta al modelo.
ESPERA_MODELO = 60


def compose(*args):
    """Ejecuta docker compose y devuelve su código y todo lo que imprimió."""
    r = subprocess.run(
        ["docker", "compose", *args], capture_output=True, text=True
    )
    return r.returncode, (r.stdout + r.stderr).strip()


def ultima_linea(texto):
    """Devuelve la última línea con contenido, recortada a 150 caracteres."""
    lineas = [ln for ln in texto.splitlines() if ln.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


def configuracion_valida():
    """STK-1: docker compose acepta el archivo."""
    codigo, texto = compose("config", "--quiet")
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "compose.yaml es valido"


def arranca():
    """STK-2: construye, levanta y espera a que los servicios estén sanos."""
    codigo, texto = compose(
        "up", "-d", "--build", "--wait", "--wait-timeout", "120"
    )
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "docker compose up --wait termino sin errores"


def servicios_sanos():
    """STK-3: cada servicio de la composición está en healthy."""
    _, texto = compose("ps", "--format", "json")
    filas = [json.loads(ln) for ln in texto.splitlines() if ln]
    # Si un servicio no tiene comprobación de salud, se toma su estado.
    estados = {f["Service"]: f["Health"] or f["State"] for f in filas}
    ok = bool(estados) and set(estados.values()) == {"healthy"}
    return ok, f"servicios: {estados}"


def api_responde():
    """STK-4: la API contesta en su puerto publicado."""
    r = httpx2.get(API + "/salud", timeout=5)
    return r.status_code == 200, f"GET {API}/salud -> {r.json()}"


def interfaz_llega_a_api():
    """STK-5: un análisis pedido a la interfaz vuelve con sus fuentes."""
    r = httpx2.get(
        INTERFAZ + "/analizar",
        params={"alerta_id": ALERTA},
        timeout=ESPERA_MODELO,
    )
    ok = r.status_code == 200 and "fuentes" in r.json()
    return ok, f"estado {r.status_code}: {r.text[:60]}"


def casos_pasan():
    """STK-6: la tabla de casos pasa contra la API levantada."""
    with httpx2.Client(base_url=API, timeout=ESPERA_MODELO) as cliente:
        resultados = [ejecutar_caso(cliente, c) for c in CASOS]
    bien = sum(1 for ok, _, _ in resultados if ok)
    return bien == len(CASOS), f"{bien} de {len(CASOS)} casos en la API"


def baja_limpia():
    """STK-7: después de apagar no queda ningún contenedor del proyecto."""
    compose("down")
    _, restantes = compose("ps", "-q")
    return restantes == "", "no queda ningun contenedor del proyecto"


# Cada comprobación: su identificador, lo que revisa y su función.
COMPROBACIONES = [
    ("STK-1", "compose.yaml valido", configuracion_valida),
    ("STK-2", "los servicios arrancan", arranca),
    ("STK-3", "todos los servicios sanos", servicios_sanos),
    ("STK-4", "la API responde", api_responde),
    ("STK-5", "la interfaz llega a la API", interfaz_llega_a_api),
    ("STK-6", "la tabla de casos pasa", casos_pasan),
    ("STK-7", "se apaga sin dejar restos", baja_limpia),
]


def ejecutar():
    """Ejecuta las comprobaciones en orden e imprime una línea por cada una."""
    cumplidas = 0
    try:
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error!r}"
            estado = "PASA " if ok else "FALLA"
            print(f"{estado} {id_} {descripcion} -> {evidencia}")
            cumplidas += 1 if ok else 0
            # Sin archivo válido o sin servicios arrancados, el resto no
            # se puede comprobar.
            if i <= 1 and not ok:
                break
    finally:
        # La composición se apaga siempre, también si algo falló.
        compose("down")
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    # El código de salida es 0 solo si se cumplen todas.
    sys.exit(0 if ejecutar() else 1)

"""Genera docs/api.md ejecutando cada ejemplo contra la aplicación.

Uso:
    python generar_api_md.py              # escribe docs/api.md
    python generar_api_md.py --comprobar  # falla si no está al día

Se ejecuta desde la raíz del repositorio. Los ejemplos que piden un
análisis o una explicación consultan a Gemini con la clave del archivo
.env: son cinco consultas cada vez. El resumen de un análisis y el texto de
una explicación los redacta Gemini y cambian de una ejecución a otra:
--comprobar compara todo lo demás.
"""
import contextlib
import json
import logging
import os
import re
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from fastapi.testclient import TestClient

from ejemplos_api import EJEMPLOS
from servicio import agente, config, logica
from servicio.main import app

# Los avisos del servicio no se imprimen mientras se ejecutan los ejemplos.
logging.getLogger("servicio").addHandler(logging.NullHandler())

SALIDA = Path("docs/api.md")
BASE = "http://127.0.0.1:8000"
CORRECTA = "Respuesta correcta."
# Variables del servicio con que se ejecuta un ejemplo que no pide otra
# cosa: ninguna, que es la configuración por omisión. La clave no está en
# la lista: queda la del archivo .env.
ENTORNO_BASE = {
    "ENTORNO": None,
    "MODO_DECISION": None,
    "AI_MODEL": None,
    "RUTA_ALERTAS": None,
    "VIGILANCIA": None,
}
# Fecha que marca el reloj del servicio mientras se ejecutan los ejemplos.
FECHA = "2026-01-01T12:00:00+00:00"
# El resumen de un análisis o el texto de una explicación dentro de una
# respuesta en JSON.
RESUMEN = re.compile(r'("(?:resumen|explicacion)": )"(?:[^"\\]|\\.)*"')


class EjemploFallido(Exception):
    """Un ejemplo no obtuvo el estado que debía."""


def regla(esquema):
    """Resume las restricciones de un campo en una frase corta."""
    partes = []
    if "minLength" in esquema and "maxLength" in esquema:
        minimo, maximo = esquema["minLength"], esquema["maxLength"]
        partes.append(f"{minimo} a {maximo} caracteres")
    if "pattern" in esquema:
        # Dentro de una tabla, la barra vertical se escribe con una barra
        # invertida delante para que no separe columnas.
        patron = esquema["pattern"].replace("|", "\\|")
        partes.append(f"formato `{patron}`")
    return ", ".join(partes) or "sin restriccion"


def esquema_de(spec, ref):
    return spec["components"]["schemas"][ref.rsplit("/", 1)[1]]


def curl(ej):
    orden = "curl -s"
    if ej["metodo"] != "GET":
        orden += f" -X {ej['metodo']}"
    orden += f" {BASE}{ej['ruta']}"
    if "json" in ej:
        cuerpo = json.dumps(ej["json"], ensure_ascii=False)
        orden += (
            " \\\n"
            '  -H "Content-Type: application/json" \\\n'
            f"  -d '{cuerpo}'"
        )
    return orden


@contextlib.contextmanager
def con_entorno(entorno):
    """Fija variables de entorno y las restaura al salir."""
    antes = {n: os.environ.get(n) for n in entorno}
    for nombre, valor in entorno.items():
        if valor is None:
            os.environ.pop(nombre, None)
        else:
            os.environ[nombre] = valor
    try:
        yield
    finally:
        for nombre, valor in antes.items():
            if valor is None:
                os.environ.pop(nombre, None)
            else:
                os.environ[nombre] = valor


def condicion(ej):
    """Frase que dice con qué variables se obtiene el ejemplo."""
    partes = [
        f"sin `{n}`" if v is None else f"con `{n}={v}`"
        for n, v in ej.get("entorno", {}).items()
    ]
    if not partes:
        return None
    unidas = " y ".join(partes)
    return f"Se obtiene arrancando el servicio {unidas}."


def ejecutar(cliente, ej):
    with con_entorno({**ENTORNO_BASE, **ej.get("entorno", {})}):
        r = cliente.request(ej["metodo"], ej["ruta"], json=ej.get("json"))
    if r.status_code != ej["estado"]:
        raise EjemploFallido(
            f"{ej['id']} obtuvo el estado {r.status_code} y debia "
            f"obtener {ej['estado']}"
        )
    return r.status_code, r.json()


def ruta_de(ejemplo_ruta):
    """/alertas/A-001/analisis se documenta bajo su plantilla."""
    partes = ejemplo_ruta.split("/")
    if len(partes) == 4 and partes[1] == "alertas":
        partes[2] = "{alerta_id}"
    return "/".join(partes)


def seccion_ejemplo(cliente, ej):
    estado, cuerpo = ejecutar(cliente, ej)
    texto = json.dumps(cuerpo, ensure_ascii=False, indent=2)
    lineas = [f"#### {ej['id']}. {ej['titulo']}", ""]
    if condicion(ej):
        lineas += [condicion(ej), ""]
    return lineas + [
        "```",
        curl(ej),
        "```",
        "",
        f"Respuesta: estado **{estado}**.",
        "",
        "```json",
        texto,
        "```",
        "",
    ]


def seccion_operacion(cliente, spec, metodo, ruta, op):
    titulo = f"## {metodo.upper()} {ruta}"
    lineas = [titulo, "", op["summary"] + ".", ""]
    if op.get("description"):
        lineas += [op["description"], ""]
    for p in op.get("parameters", []):
        lineas += [
            "**Parametro de ruta**",
            "",
            "| Nombre | Regla | Descripcion |",
            "|--------|-------|-------------|",
            f"| `{p['name']}` | {regla(p['schema'])} | "
            f"{p['description']} |",
            "",
        ]
    if "requestBody" in op:
        ref = op["requestBody"]["content"]["application/json"]
        campos = esquema_de(spec, ref["schema"]["$ref"])["properties"]
        lineas += [
            "**Cuerpo (JSON)**",
            "",
            "| Campo | Regla | Descripcion |",
            "|-------|-------|-------------|",
        ]
        for nombre, e in campos.items():
            lineas.append(
                f"| `{nombre}` | {regla(e)} | {e['description']} |"
            )
        lineas.append("")
    lineas += ["**Respuestas**", "", "| Estado | Significado |"]
    lineas.append("|--------|-------------|")
    for codigo, r in op["responses"].items():
        texto = CORRECTA if codigo == "200" else r["description"]
        lineas.append(f"| {codigo} | {texto} |")
    lineas += ["", "**Ejemplos**", ""]
    for ej in EJEMPLOS:
        es_esta = ej["metodo"] == metodo.upper()
        if es_esta and ruta_de(ej["ruta"]) == ruta:
            lineas += seccion_ejemplo(cliente, ej)
    return lineas


def seccion_errores(spec):
    campos = esquema_de(spec, "#/components/schemas/ErrorRespuesta")
    lineas = [
        "## Formato de los errores",
        "",
        "Todos los errores tienen la misma forma:",
        "",
        "| Campo | Descripcion |",
        "|-------|-------------|",
    ]
    for nombre, e in campos["properties"].items():
        lineas.append(f"| `{nombre}` | {e['description']} |")
    return lineas + [""]


def sin_ejemplos(spec):
    """Operaciones del servicio que ningún ejemplo ilustra."""
    cubiertas = {
        (ej["metodo"], ruta_de(ej["ruta"])) for ej in EJEMPLOS
    }
    return [
        f"{metodo.upper()} {ruta}"
        for ruta, metodos in spec["paths"].items()
        for metodo in metodos
        if (metodo.upper(), ruta) not in cubiertas
    ]


def olvidar():
    """Olvida lo hecho: los ejemplos parten sin análisis, sin
    explicaciones y con el modo de la configuración."""
    logica.reiniciar()
    agente.PROPUESTAS.clear()


def documento():
    cliente = TestClient(app, raise_server_exceptions=False)
    spec = app.openapi()
    lineas = [
        "# Referencia de la API",
        "",
        "Generado por `generar_api_md.py`: cada respuesta es la que "
        "el servicio devuelve. No se edita a mano.",
        "",
        f"Direccion base: {BASE}",
        "",
        "Los ejemplos se ejecutan en el orden en que aparecen y cada uno "
        "parte de lo que dejaron los anteriores. Se ejecutan con la "
        "configuracion por omision, salvo donde el ejemplo dice otra "
        "cosa, y con el reloj detenido: por eso todas las fechas son "
        "la misma. Los analisis y la explicacion los hace Gemini: los "
        "campos `resumen` y `explicacion` los redacta el modelo y su "
        "texto cambia de una ejecucion a otra.",
        "",
    ]
    # El documento sale igual cada vez que se genera, salvo los
    # resúmenes y las explicaciones: los ejemplos parten sin análisis
    # hechos, el servicio da siempre la misma fecha y las decisiones y los
    # cambios de modo van a una carpeta temporal.
    olvidar()
    reloj = agente.ahora
    agente.ahora = lambda: FECHA
    decisiones = os.path.join(tempfile.mkdtemp(), "decisiones.jsonl")
    try:
        with con_entorno({"RUTA_DECISIONES": decisiones}):
            for ruta, metodos in spec["paths"].items():
                for metodo, op in metodos.items():
                    lineas += seccion_operacion(
                        cliente, spec, metodo, ruta, op
                    )
    finally:
        agente.ahora = reloj
        olvidar()
    lineas += seccion_errores(spec)
    return "\n".join(lineas)


def sin_resumenes(texto):
    """Devuelve el documento sin el texto de los resúmenes ni el de las
    explicaciones."""
    return RESUMEN.sub(r'\1"..."', texto)


def main(argumentos):
    faltan = sin_ejemplos(app.openapi())
    if faltan:
        print("sin ejemplos: " + ", ".join(faltan))
        return 1
    # Las variables del archivo .env, entre ellas la clave.
    load_dotenv()
    if not config.modelo_configurado():
        print(
            "Falta GEMINI_API_KEY en el archivo .env: los ejemplos de "
            "analisis consultan a Gemini."
        )
        return 1
    try:
        texto = documento()
    except EjemploFallido as error:
        print(f"{error}: el documento no se escribe ni se compara")
        return 1
    if "--comprobar" in argumentos:
        actual = SALIDA.read_text(encoding="utf-8")
        if sin_resumenes(actual) != sin_resumenes(texto):
            print(f"{SALIDA} esta desactualizado: "
                  "ejecuta python generar_api_md.py")
            return 1
        print(f"{SALIDA} esta al dia con el servicio")
        return 0
    SALIDA.write_text(texto, encoding="utf-8")
    print(f"escrito {SALIDA}: {len(EJEMPLOS)} ejemplos ejecutados")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

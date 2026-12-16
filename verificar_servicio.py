"""Verifica el servicio contra los criterios de aceptación de la ficha.

Usa el cliente de pruebas de FastAPI, que llama a la aplicación
directamente, sin servidor. Ejecuta una comprobación por línea: las dos
primeras revisan la documentación y las demás son los criterios CA-01,
CA-03 a CA-11 y CA-19 de la ficha. Cada comprobación devuelve si se cumplió
y un texto con la evidencia.

Los análisis los hace el agente con Gemini: hace falta la clave en el
archivo .env y conexión a internet. Cada alerta se consulta al modelo una
sola vez, así que una ejecución completa hace tres consultas.

Ejecutar desde la raíz del repositorio: python verificar_servicio.py
Termina con código 0 si todo se cumple y con 1 si algo falla.
"""
import logging
import os
import tempfile

from dotenv import load_dotenv
from fastapi.testclient import TestClient

from servicio import logica
from servicio.main import app

# Carga las variables del archivo .env, entre ellas la clave.
load_dotenv()

# Las decisiones de esta verificación se escriben en un archivo temporal.
os.environ["RUTA_DECISIONES"] = os.path.join(
    tempfile.mkdtemp(), "decisiones.jsonl"
)

# Los avisos del servicio no se muestran: la evidencia la da cada
# comprobación.
logging.getLogger("servicio").setLevel(logging.ERROR)

cliente = TestClient(app)

# Campos que debe traer cada alerta de la lista.
CAMPOS_ALERTA = {"id", "firma", "severidad", "origen", "destino", "ruta"}


def esquema():
    return cliente.get("/openapi.json").json()


def docs_navegables():
    r = cliente.get("/docs")
    if r.status_code != 200:
        return False, f"/docs responde {r.status_code}"
    return True, f"rutas documentadas: {sorted(esquema()['paths'])}"


def campos_documentados():
    esquemas = esquema()["components"]["schemas"]
    sin = [
        f"{nombre}.{campo}"
        for nombre in ("Alerta", "Analisis", "Decision", "Bloqueo")
        for campo, datos in esquemas[nombre]["properties"].items()
        if "description" not in datos
    ]
    if sin:
        return False, f"sin descripcion: {sin}"
    return True, "todos los campos tienen descripcion"


def preparar(modo):
    """Deja el servicio en el modo indicado y sin bloqueos anteriores."""
    os.environ["MODO_DECISION"] = modo
    logica.reiniciar()


def alerta_de(firma):
    """Devuelve la primera alerta de prueba de esa firma."""
    for alerta in cliente.get("/alertas").json():
        if alerta["firma"] == firma:
            return alerta
    raise LookupError(f"no hay alerta de prueba de la firma {firma}")


def analizar(alerta):
    """Pide el análisis de una alerta y devuelve la respuesta."""
    r = cliente.post(f"/alertas/{alerta['id']}/analisis")
    if r.status_code != 200:
        # Sin análisis no hay nada que comprobar: se muestra el motivo.
        raise RuntimeError(f"estado {r.status_code}: {r.json()['mensaje']}")
    return r.json()


def ver_bloqueo(alerta):
    """Pide al endpoint de decisión el bloqueo de una alerta."""
    return cliente.get(f"/alertas/{alerta['id']}/decision").json()


def decidir(alerta, decision):
    """Envía al endpoint de decisión la decisión de una persona."""
    r = cliente.post(
        f"/alertas/{alerta['id']}/decision", json={"decision": decision}
    )
    return r.json()


def ca_01():
    alertas = cliente.get("/alertas").json()
    ok = len(alertas) == 10 and all(
        CAMPOS_ALERTA <= set(alerta) for alerta in alertas
    )
    campos = sorted(alertas[0]) if alertas else []
    return ok, f"{len(alertas)} alertas, campos {campos}"


def ca_03():
    datos = analizar(alerta_de(1000001))
    ok = {"gravedad", "accion", "fuentes"} <= set(datos)
    return ok, f"campos {sorted(datos)}"


def ca_04():
    datos = analizar(alerta_de(1000001))
    ok = "P-01.md" in datos["fuentes"] and datos["accion"] == "bloquear"
    return ok, f"accion: {datos['accion']}, fuentes: {datos['fuentes']}"


def ca_05():
    datos = analizar(alerta_de(1000009))
    ok = datos["fuentes"] == [] and datos["accion"] == "escalar"
    return ok, f"accion: {datos['accion']}, fuentes: {datos['fuentes']}"


def ca_06():
    preparar("supervisado")
    alerta = alerta_de(1000001)
    analizar(alerta)
    bloqueo = ver_bloqueo(alerta)
    ok = (
        bloqueo["estado"] == "pendiente"
        and bloqueo["direccion"] == alerta["origen"]
    )
    return ok, f"estado: {bloqueo['estado']}, de {bloqueo['direccion']}"


def ca_07():
    preparar("supervisado")
    alerta = alerta_de(1000001)
    analizar(alerta)
    bloqueo = decidir(alerta, "aprobar")
    ok = (
        bloqueo["estado"] == "aprobado"
        and bloqueo["decidido_por"] == "persona"
    )
    return ok, f"estado: {bloqueo['estado']}, por {bloqueo['decidido_por']}"


def ca_08():
    preparar("supervisado")
    alerta = alerta_de(1000001)
    analizar(alerta)
    bloqueo = decidir(alerta, "rechazar")
    ok = (
        bloqueo["estado"] == "rechazado"
        and bloqueo["decidido_por"] == "persona"
    )
    return ok, f"estado: {bloqueo['estado']}, por {bloqueo['decidido_por']}"


def ca_09():
    preparar("automatico")
    alerta = alerta_de(1000001)
    analizar(alerta)
    bloqueo = ver_bloqueo(alerta)
    ok = (
        bloqueo["estado"] == "aprobado"
        and bloqueo["decidido_por"] == "agente"
    )
    return ok, f"estado: {bloqueo['estado']}, por {bloqueo['decidido_por']}"


def ca_10():
    preparar("automatico")
    alerta = alerta_de(1000002)
    analizar(alerta)
    bloqueo = ver_bloqueo(alerta)
    return bloqueo["estado"] == "pendiente", f"estado: {bloqueo['estado']}"


def ca_11():
    preparar("supervisado")
    alerta = alerta_de(1000001)
    analizar(alerta)
    decidir(alerta, "aprobar")
    bloqueo = ver_bloqueo(alerta)
    ok = (
        bloqueo["direccion"] == alerta["origen"]
        and bloqueo["vence_en"] == 60
    )
    return ok, f"de {bloqueo['direccion']}, vence_en: {bloqueo['vence_en']}"


def ca_19():
    preparar("supervisado")
    # La segunda alerta de la firma: el modelo todavía no la analizó.
    alerta = [
        a for a in cliente.get("/alertas").json() if a["firma"] == 1000001
    ][1]
    # La clave se retira del entorno de este proceso solo durante la
    # petición.
    clave = os.environ.pop("GEMINI_API_KEY", None)
    try:
        r = cliente.post(f"/alertas/{alerta['id']}/analisis")
    finally:
        if clave is not None:
            os.environ["GEMINI_API_KEY"] = clave
    ok = (
        r.status_code == 503
        and r.json()["codigo"] == "modelo_no_disponible"
    )
    return ok, f"estado {r.status_code}, codigo: {r.json()['codigo']}"


COMPROBACIONES = [
    ("DOC-1", "documentacion en /docs", docs_navegables),
    ("DOC-2", "campos documentados", campos_documentados),
    ("CA-01", "lista de 10 alertas con sus campos", ca_01),
    ("CA-03", "analisis con gravedad, accion y fuentes", ca_03),
    ("CA-04", "firma 1000001: bloquear y cita P-01.md", ca_04),
    ("CA-05", "firma sin procedimiento: escalar", ca_05),
    ("CA-06", "supervisado: el bloqueo queda pendiente", ca_06),
    ("CA-07", "supervisado: aprueba una persona", ca_07),
    ("CA-08", "supervisado: rechaza una persona", ca_08),
    ("CA-09", "automatico: aprueba el agente", ca_09),
    ("CA-10", "automatico: sin permiso queda pendiente", ca_10),
    ("CA-11", "bloqueo con direccion y vence_en", ca_11),
    ("CA-19", "sin clave no hay analisis de reemplazo", ca_19),
]


def ejecutar(comprobaciones):
    cumplidas = 0
    for id_, descripcion, prueba in comprobaciones:
        # Una comprobación que lanza una excepción cuenta como fallida y
        # muestra el error como evidencia.
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok = False
            evidencia = f"error: {type(error).__name__}({error})"
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    print(
        f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas"
    )
    return cumplidas == len(comprobaciones)


if __name__ == "__main__":
    raise SystemExit(0 if ejecutar(COMPROBACIONES) else 1)

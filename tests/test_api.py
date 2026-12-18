"""Ejecuta la tabla de casos desde dentro, sin servidor.

El cliente de pruebas de FastAPI llama a la aplicación directamente. Una
sola función recorre toda la tabla: pytest la convierte en una prueba por
caso, con el identificador del caso como nombre.

Los casos que piden un análisis llaman a Gemini con la clave del archivo
.env. Sin clave, esos casos se saltan y pytest lo informa.

Ejecutar desde la raíz del repositorio: python -m pytest -q
"""
import os
import tempfile

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from casos import CASOS, NECESITAN_MODELO, ejecutar_caso
from servicio import config
from servicio.main import app

# Carga las variables del archivo .env, entre ellas la clave.
load_dotenv()

# Las decisiones de estas pruebas se escriben en un archivo temporal.
os.environ["RUTA_DECISIONES"] = os.path.join(
    tempfile.mkdtemp(), "decisiones.jsonl"
)

# Con raise_server_exceptions=False, una excepción interna llega como una
# respuesta 500, igual que en el servicio real, en vez de cortar la prueba.
cliente = TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_caso(caso):
    if caso["id"] in NECESITAN_MODELO and not config.modelo_configurado():
        pytest.skip("necesita GEMINI_API_KEY en el archivo .env")
    ok, estado, cuerpo = ejecutar_caso(cliente, caso)
    # El mensaje dice qué se esperaba y qué se obtuvo.
    assert ok, (
        f"{caso['id']}: esperado {caso['estado']} con "
        f"{caso['contiene']!r}, obtenido {estado}: {cuerpo[:80]}"
    )


def test_las_cifras_de_ancho_completo_no_son_un_identificador():
    # La ruta de la decisión no consulta al modelo.
    ancho_completo = "A-\uff10\uff10\uff11"
    comun = cliente.get("/alertas/A-001/decision")
    assert comun.status_code != 422
    r = cliente.get(f"/alertas/{ancho_completo}/decision")
    assert r.status_code == 422

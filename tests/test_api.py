"""Ejecuta la tabla de casos desde dentro, sin servidor.

El cliente de pruebas de FastAPI llama a la aplicación directamente. Una
sola función recorre toda la tabla: pytest la convierte en una prueba por
caso, con el identificador del caso como nombre.

Ejecutar desde la raíz del repositorio: python -m pytest -q
"""
import pytest
from fastapi.testclient import TestClient

from casos import CASOS, ejecutar_caso
from servicio.main import app

# Con raise_server_exceptions=False, una excepción interna llega como una
# respuesta 500, igual que en el servicio real, en vez de cortar la prueba.
cliente = TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_caso(caso):
    ok, estado, cuerpo = ejecutar_caso(cliente, caso)
    # El mensaje dice qué se esperaba y qué se obtuvo.
    assert ok, (
        f"{caso['id']}: esperado {caso['estado']} con "
        f"{caso['contiene']!r}, obtenido {estado}: {cuerpo[:80]}"
    )

"""Pruebas de lo que el servicio dice sobre el modelo que atiende.

Usan el cliente de pruebas de FastAPI, que llama a la aplicación sin
levantar un servidor. Ninguna consulta a Gemini: la salud no lo llama, y
sin clave el análisis se rechaza antes de salir a internet.
"""
from fastapi.testclient import TestClient

from servicio.main import app

cliente = TestClient(app, raise_server_exceptions=False)


def test_la_salud_dice_que_modelo_atiende(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("AI_MODEL", "modelo-de-prueba")
    datos = cliente.get("/salud").json()
    assert datos["modelo"] == "configurado"
    assert datos["modelo_activo"] == "modelo-de-prueba"


def test_sin_otro_nombre_atiende_el_modelo_por_omision(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    monkeypatch.delenv("AI_MODEL", raising=False)
    datos = cliente.get("/salud").json()
    assert datos["modelo_activo"] == "gemini-3.1-flash-lite"


def test_sin_clave_no_atiende_ningun_modelo_y_el_servicio_sigue_en_pie(
    monkeypatch,
):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    respuesta = cliente.get("/salud")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["estado"] == "ok"
    assert datos["modelo"] == "sin clave"
    assert datos["modelo_activo"] == "ninguno"


def test_la_salud_no_muestra_la_clave(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert "clave-de-prueba" not in cliente.get("/salud").text


def test_analizar_sin_clave_responde_503_y_no_un_analisis(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    respuesta = cliente.post("/alertas/A-001/analisis")
    assert respuesta.status_code == 503
    datos = respuesta.json()
    assert datos["codigo"] == "modelo_no_disponible"
    assert "gravedad" not in datos

"""Pruebas de cadena que no necesitan al modelo: dos componentes seguidos,
y la cadena completa cuando no hay clave.

La cadena completa con Gemini se prueba en tests/modelo/.
"""
import pytest

from servicio import cadena

ALERTA = {
    "id": "A-001",
    "firma": 1000001,
    "nombre": "LAB acceso al panel de administracion",
    "severidad": 1,
    "origen": "172.31.250.10",
    "destino": "172.31.250.20",
}
RESPUESTA = (
    '{"gravedad": "alta", "accion": "bloquear", '
    '"resumen": "Acceso al panel.", "fuentes": ["P-01.md"]}'
)


def test_lo_que_entrega_recuperar_le_sirve_a_construir_prompt():
    fragmentos = cadena.recuperar(ALERTA)
    prompt = cadena.construir_prompt(ALERTA, fragmentos)
    assert "Archivo: P-01.md" in prompt
    assert "Bloqueo automático: sí" in prompt


def test_lo_que_entrega_recuperar_le_sirve_a_empaquetar():
    fragmentos = cadena.recuperar(ALERTA)
    assert cadena.empaquetar(RESPUESTA, fragmentos)["fuentes"] == ["P-01.md"]


def test_sin_clave_la_cadena_avisa_y_no_entrega_un_analisis(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(cadena.ModeloNoDisponible):
        cadena.ejecutar(ALERTA)

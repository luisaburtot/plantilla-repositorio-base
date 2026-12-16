"""Pruebas parciales del modelo, sin red: lo que hace ModeloGemini cuando
no tiene clave.

Sin clave no hay consulta, así que estas pruebas no salen a internet. La
respuesta de Gemini se prueba aparte, en tests/modelo/.
"""
import pytest

from servicio.cadena import ModeloGemini, ModeloNoDisponible


def test_sin_clave_no_hay_respuesta(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ModeloNoDisponible):
        ModeloGemini().generar("texto del prompt")


def test_clave_vacia_cuenta_como_ausente(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with pytest.raises(ModeloNoDisponible):
        ModeloGemini().generar("texto del prompt")


def test_el_aviso_nombra_la_variable_que_falta(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ModeloNoDisponible) as error:
        ModeloGemini().generar("texto del prompt")
    assert "GEMINI_API_KEY" in str(error.value)


def test_contrato_el_aviso_es_un_texto_y_no_repite_el_prompt(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ModeloNoDisponible) as error:
        ModeloGemini().generar("contenido reservado del prompt")
    assert isinstance(str(error.value), str)
    assert "contenido reservado" not in str(error.value)

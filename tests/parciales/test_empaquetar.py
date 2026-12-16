"""Pruebas parciales de empaquetar, con respuestas y fragmentos escritos a
mano."""
import pytest

from servicio.cadena import RespuestaInvalida, empaquetar

FRAGMENTOS = [{"fuente": "P-01.md", "texto": "Acción: bloquear"}]
BIEN = (
    '{"gravedad": "alta", "accion": "bloquear", '
    '"resumen": "Acceso al panel.", "fuentes": ["P-01.md"]}'
)
# Respuestas con formas distintas, para la prueba de contrato.
VARIANTES = (
    BIEN,
    BIEN.replace('["P-01.md"]', '["P-99.md"]'),
    "```json\n" + BIEN + "\n```",
    '{"gravedad": "Baja", "accion": "ESCALAR", "resumen": "x"}',
    '{"gravedad": "media", "accion": "otra", "resumen": "x", '
    '"fuentes": "datos/procedimientos/P-01.md"}',
)


def test_una_respuesta_correcta_da_el_analisis():
    assert empaquetar(BIEN, FRAGMENTOS) == {
        "gravedad": "alta",
        "accion": "bloquear",
        "resumen": "Acceso al panel.",
        "fuentes": ["P-01.md"],
    }


def test_una_respuesta_dentro_de_una_cerca_de_codigo_se_lee_igual():
    cercada = "```json\n" + BIEN + "\n```"
    assert empaquetar(cercada, FRAGMENTOS) == empaquetar(BIEN, FRAGMENTOS)


def test_una_fuente_que_no_se_recupero_se_descarta():
    texto = BIEN.replace('["P-01.md"]', '["P-99.md", "P-01.md"]')
    assert empaquetar(texto, FRAGMENTOS)["fuentes"] == ["P-01.md"]
    assert empaquetar(BIEN, [])["fuentes"] == []


def test_una_fuente_repetida_cuenta_una_vez():
    texto = BIEN.replace('["P-01.md"]', '["P-01.md", "P-01.md"]')
    assert empaquetar(texto, FRAGMENTOS)["fuentes"] == ["P-01.md"]


def test_una_accion_desconocida_se_trata_como_escalar():
    texto = BIEN.replace('"bloquear"', '"apagar el servidor"')
    assert empaquetar(texto, FRAGMENTOS)["accion"] == "escalar"


def test_una_respuesta_que_no_es_json_se_rechaza():
    with pytest.raises(RespuestaInvalida):
        empaquetar("No puedo responder en ese formato.", FRAGMENTOS)


def test_una_gravedad_desconocida_se_rechaza():
    with pytest.raises(RespuestaInvalida):
        empaquetar(BIEN.replace('"alta"', '"critica"'), FRAGMENTOS)


def test_contrato_el_analisis_tiene_cuatro_campos_con_su_tipo():
    conocidas = [fragmento["fuente"] for fragmento in FRAGMENTOS]
    for texto in VARIANTES:
        analisis = empaquetar(texto, FRAGMENTOS)
        assert set(analisis) == {"gravedad", "accion", "resumen", "fuentes"}
        assert analisis["gravedad"] in ("alta", "media", "baja")
        assert analisis["accion"] in ("bloquear", "escalar")
        assert isinstance(analisis["resumen"], str)
        assert isinstance(analisis["fuentes"], list)
        assert all(fuente in conocidas for fuente in analisis["fuentes"])

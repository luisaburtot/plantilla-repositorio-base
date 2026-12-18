"""Pruebas parciales del generador de la referencia de la API.

Comprueban las funciones que dan forma a cada ejemplo, la asociación de un
ejemplo con su operación y la comparación del documento. No generan el
documento: eso consulta a Gemini.
"""
import pytest

import generar_api_md as g


class Respuesta:
    """Respuesta escrita a mano, con el estado que se le indique."""

    def __init__(self, estado):
        self.status_code = estado

    def json(self):
        return {"codigo": "modelo_no_disponible"}


class Cliente:
    """Cliente que devuelve siempre la misma respuesta."""

    def __init__(self, estado):
        self.estado = estado

    def request(self, metodo, ruta, json=None):
        return Respuesta(self.estado)


EJEMPLO = {
    "id": "E-04",
    "metodo": "POST",
    "ruta": "/alertas/A-001/analisis",
    "estado": 200,
}


def test_curl_de_un_get():
    ej = {"metodo": "GET", "ruta": "/salud"}
    assert g.curl(ej) == "curl -s http://127.0.0.1:8000/salud"


def test_curl_de_un_post_lleva_cabecera_y_cuerpo():
    ej = {"metodo": "POST", "ruta": "/alertas/A-001/decision",
          "json": {"a": "é"}}
    orden = g.curl(ej)
    assert "-X POST" in orden
    assert "Content-Type: application/json" in orden
    assert "'{\"a\": \"é\"}'" in orden


def test_regla_resume_longitud_y_formato():
    assert g.regla({"minLength": 3, "maxLength": 500}) == (
        "3 a 500 caracteres"
    )
    assert "A-" in g.regla({"pattern": "^A-[0-9]{3,}$"})
    assert "\\|" in g.regla({"pattern": "^(aprobar|rechazar)$"})
    assert g.regla({}) == "sin restriccion"


def test_las_rutas_de_una_alerta_se_documentan_bajo_su_plantilla():
    assert g.ruta_de("/alertas/A-001/analisis") == (
        "/alertas/{alerta_id}/analisis"
    )
    assert g.ruta_de("/alertas/A-001/decision") == (
        "/alertas/{alerta_id}/decision"
    )
    assert g.ruta_de("/alertas") == "/alertas"
    assert g.ruta_de("/salud") == "/salud"


def test_la_condicion_dice_con_que_variables_se_obtiene_un_ejemplo():
    ej = {"entorno": {"GEMINI_API_KEY": None, "MODO_DECISION": "automatico"}}
    assert g.condicion(ej) == (
        "Se obtiene arrancando el servicio sin `GEMINI_API_KEY` y con "
        "`MODO_DECISION=automatico`."
    )
    assert g.condicion({}) is None


def test_todas_las_operaciones_tienen_ejemplos():
    assert g.sin_ejemplos(g.app.openapi()) == []


def test_una_operacion_sin_ejemplos_se_nombra(monkeypatch):
    monkeypatch.setattr(g, "EJEMPLOS", g.EJEMPLOS[:1])
    faltan = g.sin_ejemplos(g.app.openapi())
    assert "POST /alertas/{alerta_id}/analisis" in faltan


def test_un_ejemplo_que_obtiene_su_estado_se_acepta():
    assert g.ejecutar(Cliente(200), EJEMPLO)[0] == 200


def test_un_ejemplo_que_obtiene_otro_estado_no_se_acepta():
    with pytest.raises(g.EjemploFallido):
        g.ejecutar(Cliente(503), EJEMPLO)


def test_la_comparacion_no_mira_el_texto_de_los_resumenes():
    uno = '{\n  "accion": "bloquear",\n  "resumen": "Un texto.",\n'
    otro = (
        '{\n  "accion": "bloquear",\n'
        '  "resumen": "Otro \\"texto\\" distinto.",\n'
    )
    assert g.sin_resumenes(uno) == g.sin_resumenes(otro)


def test_la_comparacion_si_mira_la_accion():
    uno = '{\n  "accion": "bloquear",\n  "resumen": "Un texto.",\n'
    otro = '{\n  "accion": "escalar",\n  "resumen": "Un texto.",\n'
    assert g.sin_resumenes(uno) != g.sin_resumenes(otro)

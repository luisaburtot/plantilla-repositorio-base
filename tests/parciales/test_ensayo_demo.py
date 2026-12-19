"""Pruebas del ensayo de la demo (ensayo_demo.py).

No arrancan servicios ni consultan a Gemini: prueban las funciones puras,
el caso en que los servicios no responden y la lectura del respaldo.
"""
import sys

import ensayo_demo as e


def test_hay_siete_pasos_bien_formados():
    assert len(e.PASOS) == 7
    for paso in e.PASOS:
        for clave in ("id", "titulo", "dices", "servidor", "peticion",
                      "estado", "contiene"):
            assert clave in paso, (paso["id"], clave)
        assert paso["servidor"] in e.PUERTOS


def test_si_el_servicio_no_arranca_ningun_paso_pasa_en_vacio():
    resultados, _, _ = e.ensayar({"con_modelo": None, "sin_modelo": None})
    assert len(resultados) == len(e.PASOS)
    assert not any(r["ok"] for r in resultados)


def test_hablar_mas_de_la_cuenta_no_cabe():
    ok, _ = e.tiempo(habla=70, servicio=0.0)
    assert not ok
    ok, _ = e.tiempo(habla=40, servicio=0.0)
    assert ok


def test_la_firma_es_estable_y_la_huella_cambia_con_el_estado():
    uno = [{"id": "PASO-1", "estado": 200, "ok": True}]
    otro = [{"id": "PASO-1", "estado": 503, "ok": False}]
    assert e.firma(uno) == [("PASO-1", 200, True)]
    assert e.huella(uno) != e.huella(otro)


def test_un_paso_que_responde_otro_estado_falla():
    paso = e.PASOS[0]
    ok, _ = e.evaluar(paso, 500, "lo que sea", 0.1)
    assert not ok
    ok, evidencia = e.evaluar(paso, paso["estado"], "", 0.1)
    assert not ok
    assert "no contiene" in evidencia


def test_el_servicio_arranca_con_el_python_que_ejecuta_el_ensayo():
    orden = e.orden_del_servicio(8001)
    assert orden[0] == sys.executable
    assert orden[-2:] == ["--port", "8001"]


def test_si_el_servicio_deja_de_responder_el_paso_falla(monkeypatch):
    def sin_respuesta(puerto, peticion):
        raise OSError("sin respuesta")

    monkeypatch.setattr(e, "pedir", sin_respuesta)
    servidores = {"con_modelo": object(), "sin_modelo": object()}
    resultados, _, _ = e.ensayar(servidores)
    assert not any(r["ok"] for r in resultados)
    assert "no respondio" in resultados[0]["evidencia"]


# Respuesta que el paso 4 espera: una alerta que no existe.
NO_EXISTE = '{"codigo":"no_encontrado","mensaje":"No existe la alerta."}'


def test_un_paso_con_la_respuesta_esperada_pasa():
    ok, _ = e.evaluar(e.PASOS[3], 404, NO_EXISTE, 0.1)
    assert ok


def test_una_respuesta_lenta_falla():
    lenta = e.TOPE_DE_RESPUESTA + 1
    ok, evidencia = e.evaluar(e.PASOS[3], 404, NO_EXISTE, lenta)
    assert not ok
    assert "tardo" in evidencia


def pagina_de_respaldo():
    """Un respaldo en el que cada paso respondio lo que debia."""
    resultados = [
        {"id": p["id"], "ok": True, "estado": p["estado"],
         "cuerpo": " ".join(p["contiene"])}
        for p in e.PASOS
    ]
    return e.documento(resultados)


def test_un_respaldo_con_una_respuesta_cambiada_no_esta_vigente():
    pagina = pagina_de_respaldo()
    assert e.respaldo_vigente(pagina)
    otro_texto = pagina.replace("modelo_no_disponible", "otro_codigo")
    assert not e.respaldo_vigente(otro_texto)
    otro_estado = pagina.replace("Respuesta (503):", "Respuesta (200):")
    assert not e.respaldo_vigente(otro_estado)

"""Pruebas del medidor del guion (medir_guion.py).

Cada una parte del guion real del proyecto y le provoca un fallo, y
comprueba que el medidor lo nombra. No usan red ni clave. Tampoco ejecutan
las pruebas del proyecto, que ejecutarian otra vez este archivo: la cuenta
de pruebas se sustituye por un numero.
"""
import re

import medir_guion as m

TEXTO = m.GUION.read_text(encoding="utf-8")
# Cifra de pruebas que dice el guion.
DICE = int(re.search(r"(\d+)\s+pruebas", TEXTO).group(1))


def test_el_guion_del_proyecto_cumple_las_reglas(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE)
    for regla in (
        m.secciones_y_tiempo, m.palabras_por_seccion, m.identificadores,
        m.riesgos_mayores, m.cifras, m.tecnologias, m.diapositivas,
        m.demo_coincide, m.pendientes_y_secretos,
    ):
        ok, evidencia = regla(TEXTO)
        assert ok, f"{regla.__name__}: {evidencia}"


def test_una_seccion_que_no_cabe_en_su_tiempo_falla():
    largo = TEXTO.replace(
        "## 1. Problema (1 min)",
        "## 1. Problema (1 min)\nUna frase de relleno. " * 30,
    )
    ok, evidencia = m.palabras_por_seccion(largo)
    assert not ok
    assert "problema" in evidencia


def test_un_tiempo_que_no_suma_ocho_falla():
    ok, evidencia = m.secciones_y_tiempo(
        TEXTO.replace("## 2. Arquitectura (2 min)",
                      "## 2. Arquitectura (3 min)")
    )
    assert not ok
    assert "9" in evidencia


def test_un_identificador_que_no_existe_falla():
    ok, evidencia = m.identificadores(TEXTO + "\nCita falsa D-99.")
    assert not ok
    assert "D-99" in evidencia


def test_la_alerta_a_001_no_se_confunde_con_un_identificador():
    assert m.citados("La alerta A-001 y el ataque A-01.") == {"A-01"}


def test_quitar_el_riesgo_de_mayor_residual_falla():
    sin = TEXTO.replace("R-06", "R-02")
    ok, evidencia = m.riesgos_mayores(sin)
    assert not ok
    assert "R-06" in evidencia


def test_un_paso_de_la_demo_que_no_coincide_falla():
    otro = TEXTO.replace("- PASO-1 Servicio vivo", "- PASO-1 Otra cosa")
    ok, evidencia = m.demo_coincide(otro)
    assert not ok
    assert "PASO-1" in evidencia


def test_un_paso_de_menos_en_el_guion_falla():
    sin = TEXTO.replace("- PASO-7 Una falla honesta sin modelo\n", "")
    ok, evidencia = m.demo_coincide(sin)
    assert not ok
    assert "6 pasos" in evidencia


def test_un_guion_sin_pasos_falla():
    sin = re.sub(r"(?m)^- PASO-\d+ .*\n", "", TEXTO)
    ok, evidencia = m.demo_coincide(sin)
    assert not ok
    assert "no lista pasos" in evidencia


def test_una_cifra_vieja_falla(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE + 1)
    ok, evidencia = m.cifras(TEXTO)
    assert not ok
    assert f"dice {DICE} pruebas y hay {DICE + 1}" in evidencia


def test_las_cifras_vigentes_pasan(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE)
    ok, evidencia = m.cifras(TEXTO)
    assert ok, evidencia


def test_un_guion_sin_cifras_no_pasa_en_vacio():
    ok, _ = m.cifras("Un guion sin numeros.")
    assert not ok


def test_una_marca_de_pendiente_falla():
    ok, _ = m.pendientes_y_secretos(TEXTO + "\n[COMPLETAR] algo.")
    assert not ok

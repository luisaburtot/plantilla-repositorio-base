"""Pruebas parciales de las reglas del laboratorio y de sus procedimientos
(laboratorio/reglas/laboratorio.rules y datos/procedimientos).

Leen los archivos del repositorio. No levantan Suricata ni consultan al
modelo.
"""
import re

import descargar_documentacion as d
from servicio.cadena import cargar_procedimientos, recuperar

# Palabras clave de una regla que no tienen una sección de documentación.
SIN_SECCION = {"msg", "sid", "rev"}


def reglas():
    """Devuelve las reglas del laboratorio por número de firma."""
    texto = d.REGLAS.read_text(encoding="utf-8")
    return {regla["sid"]: regla for regla in d.leer_reglas(texto)}


def test_cada_firma_aparece_una_sola_vez():
    texto = d.REGLAS.read_text(encoding="utf-8")
    numeros = [regla["sid"] for regla in d.leer_reglas(texto)]
    assert len(numeros) == len(set(numeros))


def test_cada_procedimiento_es_de_una_firma_que_tiene_regla():
    assert set(cargar_procedimientos()) <= set(reglas())


def test_la_unica_firma_sin_procedimiento_es_la_que_se_escala():
    assert sorted(set(reglas()) - set(cargar_procedimientos())) == [1000009]


def test_todos_los_procedimientos_indican_bloquear():
    for procedimiento in cargar_procedimientos().values():
        assert procedimiento["accion"] == "bloquear"


def test_solo_el_ping_reserva_su_bloqueo_a_una_persona():
    automatico = {
        firma: procedimiento["automatico"]
        for firma, procedimiento in cargar_procedimientos().items()
    }
    assert automatico == {
        1000001: True,
        1000002: False,
        1000003: True,
        1000004: True,
        1000005: True,
        1000006: True,
    }


def test_cada_firma_nueva_recupera_su_procedimiento():
    archivos = {
        1000003: "P-03.md",
        1000004: "P-04.md",
        1000005: "P-05.md",
        1000006: "P-06.md",
    }
    for firma, archivo in archivos.items():
        fragmentos = recuperar({"firma": firma})
        assert [f["fuente"] for f in fragmentos] == [archivo]


def test_cada_palabra_clave_tiene_su_seccion_de_documentacion():
    for regla in reglas().values():
        for palabra in regla["palabras"]:
            assert palabra in d.SECCIONES or palabra in SIN_SECCION, palabra


def test_el_procedimiento_dice_el_mismo_conteo_que_su_regla():
    procedimientos = cargar_procedimientos()
    for firma, regla in reglas().items():
        conteo = re.search(r"count (\d+), seconds (\d+)", regla["regla"])
        if conteo is None:
            continue
        texto = procedimientos[firma]["texto"]
        veces, segundos = conteo.groups()
        assert f" {veces} " in texto
        assert f" {segundos} segundos" in texto


def test_el_barrido_no_cuenta_el_puerto_web():
    assert "-> any !80 " in reglas()[1000006]["regla"]

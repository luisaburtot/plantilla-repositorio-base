"""Pruebas parciales de recuperar: el procedimiento de la firma de una alerta.

Leen los procedimientos del repositorio, en datos/procedimientos, y no
necesitan nada más.
"""
from servicio.cadena import recuperar


def test_firma_con_procedimiento_devuelve_su_archivo():
    fragmentos = recuperar({"firma": 1000001})
    assert [f["fuente"] for f in fragmentos] == ["P-01.md"]


def test_el_texto_trae_las_lineas_del_procedimiento():
    texto = recuperar({"firma": 1000002})[0]["texto"]
    assert "Acción: bloquear" in texto
    assert "Bloqueo automático: no" in texto


def test_firma_sin_procedimiento_devuelve_lista_vacia():
    assert recuperar({"firma": 1000009}) == []


def test_firma_desconocida_devuelve_lista_vacia():
    assert recuperar({"firma": 42}) == []


def test_contrato_cada_fragmento_tiene_fuente_y_texto():
    for firma in (1000001, 1000002, 1000009, 42):
        fragmentos = recuperar({"firma": firma})
        assert isinstance(fragmentos, list)
        for fragmento in fragmentos:
            assert set(fragmento) == {"fuente", "texto"}
            assert isinstance(fragmento["fuente"], str)
            assert isinstance(fragmento["texto"], str)

"""Pruebas de los contratos que la cadena exige entre sus componentes."""
import pytest

from servicio import cadena
from servicio.contratos import ContratoIncumplido, Fragmento, exigir

ALERTA = {"firma": 1000001, "origen": "172.31.250.10"}


def test_un_fragmento_correcto_cumple_el_contrato():
    fragmentos = [{"fuente": "P-01.md", "texto": "Acción: bloquear"}]
    exigir(list[Fragmento], fragmentos, "recuperar")


def test_un_campo_con_otro_nombre_nombra_al_componente():
    fragmentos = [{"fuente": "P-01.md", "contenido": "Acción: bloquear"}]
    with pytest.raises(ContratoIncumplido) as error:
        exigir(list[Fragmento], fragmentos, "recuperar")
    mensaje = str(error.value)
    assert mensaje.startswith("recuperar no cumple su contrato")
    assert "0.texto: Field required" in mensaje
    assert "0.contenido: Extra inputs are not permitted" in mensaje


def test_el_mensaje_no_incluye_el_contenido_recibido():
    fragmentos = [{"fuente": "P-01.md", "contenido": "SECRETO"}]
    with pytest.raises(ContratoIncumplido) as error:
        exigir(list[Fragmento], fragmentos, "recuperar")
    assert "SECRETO" not in str(error.value)


def test_la_cadena_rechaza_un_recuperador_con_otro_contrato(
    monkeypatch,
):
    monkeypatch.setattr(
        cadena, "recuperar", lambda alerta: [{"contenido": "x"}]
    )
    with pytest.raises(ContratoIncumplido) as error:
        cadena.ejecutar(ALERTA)
    assert "recuperar" in str(error.value)


def test_un_objeto_no_cumple_el_contrato_de_generar():
    with pytest.raises(ContratoIncumplido) as error:
        exigir(str, {"respuesta": "La accion es bloquear."}, "generar")
    assert str(error.value).startswith("generar no cumple su contrato")

"""Pruebas parciales de la decisión de bloqueo del agente
(servicio/agente.py).

Cada prueba llama a un paso del agente con un estado escrito a mano, sin
ejecutar el grafo y sin consultar al modelo.
"""
import pytest

from servicio import agente, logica

ALERTA = {"id": "A-001", "origen": "172.31.250.10"}
# Procedimientos como los entrega la cadena: el primero autoriza el bloqueo
# automático y el segundo no.
P01 = {"archivo": "P-01.md", "accion": "bloquear", "automatico": True}
P02 = {"archivo": "P-02.md", "accion": "bloquear", "automatico": False}
PROPUESTA = {
    "gravedad": "alta",
    "accion": "bloquear",
    "resumen": "Acceso al panel.",
    "fuentes": ["P-01.md"],
}
# Campos de un bloqueo y el tipo de cada uno.
CAMPOS = {
    "alerta_id": str,
    "direccion": str,
    "estado": str,
    "modo": str,
    "decidido_por": str,
    "fecha": str,
    "vence_en": int,
}


def accion_verificada(propuesta, procedimiento):
    """Devuelve la acción que deja el paso verificar."""
    estado = {"propuesta": propuesta, "procedimiento": procedimiento}
    return agente.verificar(estado)["analisis"]["accion"]


def bloqueo_propuesto(modo):
    """Devuelve el bloqueo que anota el paso proponer para ALERTA."""
    estado = {
        "alerta": ALERTA,
        "analisis": dict(PROPUESTA),
        "modo": modo,
    }
    return agente.proponer(estado)["bloqueo"]


def test_con_propuesta_cita_y_procedimiento_se_bloquea():
    assert accion_verificada(PROPUESTA, P01) == "bloquear"


def test_sin_cita_del_procedimiento_se_escala():
    sin_cita = dict(PROPUESTA, fuentes=[])
    assert accion_verificada(sin_cita, P01) == "escalar"


def test_si_el_procedimiento_no_indica_bloquear_se_escala():
    solo_escala = dict(P01, accion="escalar")
    assert accion_verificada(PROPUESTA, solo_escala) == "escalar"


def test_sin_procedimiento_se_escala():
    sin_fuentes = dict(PROPUESTA, fuentes=[])
    assert accion_verificada(sin_fuentes, {}) == "escalar"


def test_el_bloqueo_nace_pendiente_con_su_direccion_y_su_plazo():
    bloqueo = bloqueo_propuesto("supervisado")
    assert bloqueo["estado"] == "pendiente"
    assert bloqueo["direccion"] == "172.31.250.10"
    assert bloqueo["vence_en"] == 60
    assert bloqueo["decidido_por"] == ""


def test_una_alerta_que_se_escala_no_tiene_bloqueo():
    estado = {
        "alerta": ALERTA,
        "analisis": dict(PROPUESTA, accion="escalar"),
        "modo": "supervisado",
    }
    assert agente.proponer(estado)["bloqueo"] == {}


def test_en_automatico_y_con_permiso_aprueba_el_agente():
    estado = {
        "bloqueo": bloqueo_propuesto("automatico"),
        "procedimiento": P01,
    }
    bloqueo = agente.supervisar(estado)["bloqueo"]
    assert bloqueo["estado"] == "aprobado"
    assert bloqueo["decidido_por"] == "agente"
    assert bloqueo["fecha"]


def test_la_decision_de_una_persona_deja_su_nombre_y_no_cambia_el_modo():
    assert agente.decidir_pendiente("aprobar", False) == {
        "estado": "aprobado",
        "decidido_por": "persona",
    }
    assert agente.decidir_pendiente("rechazar", True) == {
        "estado": "rechazado",
        "decidido_por": "persona",
    }


def test_al_pasar_a_automatico_el_agente_aprueba_el_pendiente_con_permiso():
    assert agente.decidir_pendiente(agente.RETOMAR, True) == {
        "estado": "aprobado",
        "modo": "automatico",
        "decidido_por": "agente",
    }


def test_al_pasar_a_automatico_el_agente_no_aprueba_sin_permiso():
    with pytest.raises(ValueError):
        agente.decidir_pendiente(agente.RETOMAR, False)


def test_contrato_el_bloqueo_tiene_sus_campos_y_sus_tipos():
    pendiente = bloqueo_propuesto("automatico")
    estado = {"bloqueo": pendiente, "procedimiento": P01}
    aprobado = agente.supervisar(estado)["bloqueo"]
    for bloqueo in (pendiente, aprobado):
        assert set(bloqueo) == set(CAMPOS)
        for campo, tipo in CAMPOS.items():
            assert isinstance(bloqueo[campo], tipo)


def test_limitacion_lim_04_una_decision_ya_tomada_no_se_cambia(monkeypatch):
    # Lo que el servicio no hace: LIM-04 de docs/limitaciones.md.
    aprobado = {
        "alerta_id": "A-001",
        "direccion": "172.31.250.10",
        "estado": "aprobado",
        "modo": "automatico",
        "decidido_por": "agente",
        "fecha": "2026-01-01T12:00:00+00:00",
        "vence_en": 60,
    }
    monkeypatch.setattr(
        logica, "consultar_bloqueo", lambda alerta_id: dict(aprobado)
    )
    assert logica.decidir("A-001", "rechazar") == aprobado

"""Pruebas parciales del modo de decisión en marcha, del registro de
respuestas, de las alertas iguales y de las explicaciones que lleva el
servicio (servicio/logica.py).

Los registros se escriben en una carpeta temporal y el modelo lo reemplaza
uno escrito en la prueba. No consultan a Gemini.
"""
import json

import pytest

from servicio import agente, cadena, logica

PRUEBA = "datos/documentacion_prueba"

# Lo que propondría la cadena para una alerta de cada firma con
# procedimiento: A-001 es de la firma de P-01 y A-005 de la de P-02.
PROPUESTAS = {
    "A-001": {
        "gravedad": "alta",
        "accion": "bloquear",
        "resumen": "Acceso al panel.",
        "fuentes": ["P-01.md"],
    },
    "A-005": {
        "gravedad": "baja",
        "accion": "bloquear",
        "resumen": "Sondeo con ping.",
        "fuentes": ["P-02.md"],
    },
}


@pytest.fixture
def limpio(monkeypatch, tmp_path):
    """Deja el servicio como recién arrancado, antes y después."""
    ruta = tmp_path / "registros" / "decisiones.jsonl"
    monkeypatch.setenv("RUTA_DECISIONES", str(ruta))
    monkeypatch.delenv("MODO_DECISION", raising=False)
    monkeypatch.setenv("RUTA_DOCUMENTACION", PRUEBA)
    logica.reiniciar()
    yield ruta
    logica.reiniciar()


@pytest.fixture
def con_propuestas(monkeypatch):
    """Deja al agente con la propuesta de cada alerta, sin el modelo."""
    monkeypatch.setattr(agente, "PROPUESTAS", dict(PROPUESTAS))


def lineas(ruta):
    """Devuelve las líneas de un registro, cada una como un diccionario."""
    texto = ruta.read_text("utf-8")
    return [json.loads(linea) for linea in texto.splitlines()]


def test_sin_cambios_el_modo_es_el_de_la_configuracion(limpio, monkeypatch):
    assert logica.estado_del_modo() == {
        "modo": "supervisado",
        "decidido_por": "configuracion",
        "fecha": "",
    }
    monkeypatch.setenv("MODO_DECISION", "automatico")
    assert logica.modo_actual() == "automatico"
    assert logica.estado_del_modo()["decidido_por"] == "configuracion"


def test_una_persona_cambia_el_modo_y_queda_anotado(limpio):
    estado = logica.cambiar_modo("automatico")
    assert estado["modo"] == "automatico"
    assert estado["decidido_por"] == "persona"
    assert estado["fecha"]
    assert logica.modo_actual() == "automatico"
    anotado = lineas(limpio.parent / "modos.jsonl")
    assert anotado == [
        {
            "modo": "automatico",
            "anterior": "supervisado",
            "decidido_por": "persona",
            "fecha": estado["fecha"],
        }
    ]


def test_el_modo_elegido_vale_mas_que_la_configuracion(limpio, monkeypatch):
    monkeypatch.setenv("MODO_DECISION", "automatico")
    logica.cambiar_modo("supervisado")
    assert logica.modo_actual() == "supervisado"


def test_pedir_el_modo_vigente_no_anota_nada(limpio):
    estado = logica.cambiar_modo("supervisado")
    assert estado["decidido_por"] == "configuracion"
    assert not (limpio.parent / "modos.jsonl").exists()


def test_un_modo_que_no_existe_no_cambia_nada(limpio):
    assert logica.cambiar_modo("otro")["modo"] == "supervisado"
    assert not (limpio.parent / "modos.jsonl").exists()


def test_reiniciar_vuelve_al_modo_de_la_configuracion(limpio):
    logica.cambiar_modo("automatico")
    logica.reiniciar()
    assert logica.estado_del_modo()["decidido_por"] == "configuracion"
    assert logica.modo_actual() == "supervisado"


def test_al_pasar_a_automatico_el_agente_aprueba_lo_pendiente_autorizado(
    limpio, con_propuestas
):
    logica.analizar("A-001")
    assert logica.consultar_bloqueo("A-001")["estado"] == "pendiente"
    logica.cambiar_modo("automatico")
    bloqueo = logica.consultar_bloqueo("A-001")
    assert bloqueo["estado"] == "aprobado"
    assert bloqueo["decidido_por"] == "agente"
    assert bloqueo["modo"] == "automatico"
    assert bloqueo["fecha"]
    # La decisión queda en el registro, como cualquier otra.
    assert lineas(limpio) == [bloqueo]


def test_al_pasar_a_automatico_sigue_pendiente_lo_que_pide_una_persona(
    limpio, con_propuestas
):
    logica.analizar("A-005")
    logica.cambiar_modo("automatico")
    assert logica.consultar_bloqueo("A-005")["estado"] == "pendiente"
    assert not limpio.exists()
    # La persona todavía puede decidirlo.
    bloqueo = logica.decidir("A-005", "aprobar")
    assert bloqueo["estado"] == "aprobado"
    assert bloqueo["decidido_por"] == "persona"


def test_al_pasar_a_automatico_no_cambia_lo_que_ya_se_decidio(
    limpio, con_propuestas
):
    logica.analizar("A-001")
    rechazado = logica.decidir("A-001", "rechazar")
    logica.cambiar_modo("automatico")
    assert logica.consultar_bloqueo("A-001") == rechazado
    assert lineas(limpio) == [rechazado]


def test_volver_a_supervisado_no_decide_ningun_pendiente(
    limpio, con_propuestas
):
    logica.cambiar_modo("automatico")
    # En automático, el bloqueo que el procedimiento reserva a una persona
    # queda pendiente.
    logica.analizar("A-005")
    logica.cambiar_modo("supervisado")
    assert logica.consultar_bloqueo("A-005")["estado"] == "pendiente"
    assert not limpio.exists()


def test_el_bloqueo_retomado_va_en_las_respuestas_despues_del_cambio(
    limpio, con_propuestas, monkeypatch
):
    monkeypatch.setattr(
        logica.agente, "ahora", lambda: "2026-01-01T12:00:00+00:00"
    )
    logica.analizar("A-001")
    logica.cambiar_modo("automatico")
    respuestas = logica.respuestas()
    # La más reciente va primero: el bloqueo que aprobó el agente.
    assert [r["tipo"] for r in respuestas] == ["bloqueo", "modo"]
    assert respuestas[0]["alerta_id"] == "A-001"
    assert respuestas[0]["decidido_por"] == "agente"


def test_una_alerta_igual_a_otra_pendiente_no_se_analiza(
    limpio, con_propuestas
):
    logica.analizar("A-001")
    # A-002 tiene la misma firma y el mismo origen que A-001.
    logica.atender(logica.buscar_alerta("A-002"))
    assert logica.estado_de("A-002") is None
    alertas = {a["id"]: a for a in logica.alertas_con_estado()}
    assert alertas["A-002"]["igual_a"] == "A-001"
    assert alertas["A-001"]["igual_a"] is None
    assert alertas["A-003"]["igual_a"] is None


def test_una_alerta_de_otra_firma_si_se_analiza(limpio, con_propuestas):
    logica.analizar("A-001")
    logica.atender(logica.buscar_alerta("A-005"))
    assert logica.estado_de("A-005")["analisis"]["accion"] == "bloquear"
    assert logica.OMITIDAS == {}


def test_una_alerta_igual_analizada_a_mano_ya_no_dice_a_cual_es_igual(
    limpio, monkeypatch
):
    propuestas = dict(PROPUESTAS, **{"A-002": PROPUESTAS["A-001"]})
    monkeypatch.setattr(agente, "PROPUESTAS", propuestas)
    logica.analizar("A-001")
    logica.atender(logica.buscar_alerta("A-002"))
    logica.analizar("A-002")
    alertas = {a["id"]: a for a in logica.alertas_con_estado()}
    assert alertas["A-002"]["analisis"] is not None
    assert alertas["A-002"]["igual_a"] is None


def test_pasado_el_plazo_y_sin_bloqueo_en_curso_la_igual_se_analiza(
    limpio, monkeypatch
):
    propuestas = dict(PROPUESTAS, **{"A-002": PROPUESTAS["A-001"]})
    monkeypatch.setattr(agente, "PROPUESTAS", propuestas)
    logica.analizar("A-001")
    logica.decidir("A-001", "rechazar")
    # El análisis de A-001 quedó atrás en el tiempo.
    logica.MOMENTOS["A-001"] -= logica.SEGUNDOS_ENTRE_IGUALES + 1
    logica.atender(logica.buscar_alerta("A-002"))
    assert logica.estado_de("A-002")["bloqueo"]["estado"] == "pendiente"


def test_sin_registros_no_hay_respuestas(limpio):
    assert logica.respuestas() == []


def test_las_respuestas_juntan_bloqueos_y_cambios_de_modo(limpio):
    limpio.parent.mkdir(parents=True)
    bloqueo = {
        "alerta_id": "A-001",
        "direccion": "172.31.250.10",
        "estado": "aprobado",
        "modo": "automatico",
        "decidido_por": "agente",
        "fecha": "2026-01-01T12:00:05+00:00",
        "vence_en": 60,
    }
    limpio.write_text(json.dumps(bloqueo) + "\nesto no es JSON\n", "utf-8")
    cambio = {
        "modo": "automatico",
        "anterior": "supervisado",
        "decidido_por": "persona",
        "fecha": "2026-01-01T12:00:00+00:00",
    }
    (limpio.parent / "modos.jsonl").write_text(
        json.dumps(cambio) + "\n", "utf-8"
    )
    respuestas = logica.respuestas()
    # La más reciente va primero; la línea que no es JSON se salta.
    assert [r["tipo"] for r in respuestas] == ["bloqueo", "modo"]
    assert respuestas[0] == {
        "tipo": "bloqueo",
        "fecha": "2026-01-01T12:00:05+00:00",
        "decidido_por": "agente",
        "alerta_id": "A-001",
        "direccion": "172.31.250.10",
        "estado": "aprobado",
        "vence_en": 60,
        "modo": "automatico",
        "anterior": "",
    }
    assert respuestas[1]["anterior"] == "supervisado"
    assert respuestas[1]["alerta_id"] == ""
    assert respuestas[1]["vence_en"] == 0


def test_entre_dos_respuestas_de_la_misma_fecha_va_primero_la_ultima(
    limpio, monkeypatch
):
    monkeypatch.setattr(
        logica.agente, "ahora", lambda: "2026-01-01T12:00:00+00:00"
    )
    logica.cambiar_modo("automatico")
    logica.cambiar_modo("supervisado")
    assert [r["modo"] for r in logica.respuestas()] == [
        "supervisado", "automatico",
    ]


def test_el_registro_entrega_un_maximo_de_respuestas(limpio):
    limpio.parent.mkdir(parents=True)
    cambio = {"modo": "automatico", "anterior": "supervisado",
              "decidido_por": "persona", "fecha": "2026-01-01T12:00:00+00:00"}
    texto = (json.dumps(cambio) + "\n") * (logica.MAXIMO_RESPUESTAS + 5)
    (limpio.parent / "modos.jsonl").write_text(texto, "utf-8")
    assert len(logica.respuestas()) == logica.MAXIMO_RESPUESTAS


def test_la_documentacion_de_prueba_se_informa(limpio):
    assert logica.documentacion() == {
        "version": "prueba",
        "descargado": "2026-01-01T12:00:00+00:00",
        "textos": ["suricata-http-uri.txt", "suricata-itype.txt"],
        "firmas": [1000001, 1000002],
    }


def test_sin_descarga_la_documentacion_va_vacia(limpio, monkeypatch, tmp_path):
    monkeypatch.setenv("RUTA_DOCUMENTACION", str(tmp_path / "no-existe"))
    assert logica.documentacion() == {
        "version": "", "descargado": "", "textos": [], "firmas": [],
    }


def test_una_alerta_que_no_existe_no_tiene_explicacion(limpio):
    assert logica.explicar("A-999") is None


def test_la_explicacion_se_pide_una_vez_y_queda_en_la_alerta(
    limpio, monkeypatch
):
    pedidas = []

    def explicar(alerta):
        pedidas.append(alerta["id"])
        return {
            "explicacion": "Mira.",
            "documentacion": ["suricata-http-uri.txt"],
            "version": "prueba",
        }

    monkeypatch.setattr(cadena, "explicar", explicar)
    primera = logica.explicar("A-001")
    assert logica.explicar("A-001") is primera
    assert pedidas == ["A-001"]
    alertas = {a["id"]: a for a in logica.alertas_con_estado()}
    assert alertas["A-001"]["explicacion"] == primera
    assert alertas["A-002"]["explicacion"] is None


def test_el_explicador_intenta_cada_alerta_analizada_una_sola_vez(
    limpio, monkeypatch
):
    pedidas = []

    def explicar(alerta):
        pedidas.append(alerta["id"])
        raise cadena.ModeloNoDisponible("sin modelo")

    monkeypatch.setattr(cadena, "explicar", explicar)
    # Dos alertas que el agente ya analizó.
    logica.HILOS["A-001"] = {}
    logica.HILOS["A-005"] = {}
    logica.explicar_pendiente()
    logica.explicar_pendiente()
    logica.explicar_pendiente()
    assert pedidas == ["A-001", "A-005"]
    assert logica.EXPLICACIONES == {}


def test_el_explicador_no_repite_una_explicacion_que_no_se_mostro(
    limpio, monkeypatch
):
    pedidas = []

    def explicar(alerta):
        pedidas.append(alerta["id"])
        return {
            "explicacion": cadena.EXPLICACION_SIN_RESPALDO,
            "documentacion": [],
            "version": "prueba",
        }

    monkeypatch.setattr(cadena, "explicar", explicar)
    logica.HILOS["A-001"] = {}
    logica.explicar_pendiente()
    logica.explicar_pendiente()
    assert pedidas == ["A-001"]


def test_el_explicador_no_falla_si_la_firma_no_tiene_documentacion(
    limpio, monkeypatch
):
    def explicar(alerta):
        raise cadena.SinDocumentacion("sin textos")

    monkeypatch.setattr(cadena, "explicar", explicar)
    logica.HILOS["A-009"] = {}
    logica.explicar_pendiente()
    assert "A-009" in logica.INTENTADAS

"""Pruebas parciales de las operaciones del panel (servicio/main.py) y de
las rutas de la interfaz que las usan (interfaz/main.py).

El cliente de pruebas llama a la aplicación directamente. El modelo lo
reemplaza uno escrito en la prueba: no consultan a Gemini.
"""
import importlib.util
import json

import pytest
from fastapi.testclient import TestClient

from servicio import agente, cadena, logica
from servicio.main import app

PRUEBA = "datos/documentacion_prueba"

cliente = TestClient(app, raise_server_exceptions=False)


class ModeloFijo:
    """Devuelve una explicación que cita el primer archivo del prompt."""

    def generar(self, prompt):
        archivo = prompt.split("Archivo: ")[1].splitlines()[0]
        return json.dumps(
            {"explicacion": "Mira el trafico.", "documentacion": [archivo]}
        )


@pytest.fixture
def limpio(monkeypatch, tmp_path):
    """Deja el servicio como recién arrancado, antes y después."""
    ruta = tmp_path / "registros" / "decisiones.jsonl"
    monkeypatch.setenv("RUTA_DECISIONES", str(ruta))
    monkeypatch.delenv("MODO_DECISION", raising=False)
    monkeypatch.setenv("RUTA_DOCUMENTACION", PRUEBA)
    monkeypatch.setattr(cadena, "ModeloGemini", ModeloFijo)
    logica.reiniciar()
    yield
    logica.reiniciar()


@pytest.fixture
def interfaz():
    """Carga la interfaz desde su archivo: no es un paquete del servicio."""
    spec = importlib.util.spec_from_file_location(
        "interfaz_main", "interfaz/main.py"
    )
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_el_modo_se_consulta(limpio):
    r = cliente.get("/modo")
    assert r.status_code == 200
    assert r.json() == {
        "modo": "supervisado", "decidido_por": "configuracion", "fecha": "",
    }


def test_el_modo_se_cambia_y_la_salud_lo_muestra(limpio):
    r = cliente.put("/modo", json={"modo": "automatico"})
    assert r.status_code == 200
    assert r.json()["modo"] == "automatico"
    assert r.json()["decidido_por"] == "persona"
    assert cliente.get("/salud").json()["modo"] == "automatico"
    assert cliente.get("/modo").json() == r.json()


def test_un_modo_desconocido_se_rechaza_con_422(limpio):
    r = cliente.put("/modo", json={"modo": "manual"})
    assert r.status_code == 422
    assert r.json()["codigo"] == "entrada_invalida"
    assert r.json()["campos"][0]["campo"] == "modo"
    assert cliente.get("/modo").json()["modo"] == "supervisado"


def test_el_cambio_de_modo_aparece_en_las_respuestas(limpio):
    assert cliente.get("/respuestas").json() == []
    cliente.put("/modo", json={"modo": "automatico"})
    respuestas = cliente.get("/respuestas").json()
    assert len(respuestas) == 1
    assert respuestas[0]["tipo"] == "modo"
    assert respuestas[0]["modo"] == "automatico"
    assert respuestas[0]["anterior"] == "supervisado"
    assert respuestas[0]["decidido_por"] == "persona"


def test_la_documentacion_descargada_se_consulta(limpio):
    r = cliente.get("/documentacion")
    assert r.status_code == 200
    assert r.json()["version"] == "prueba"
    assert r.json()["firmas"] == [1000001, 1000002]


def test_sin_descarga_la_documentacion_responde_vacia(
    limpio, monkeypatch, tmp_path
):
    monkeypatch.setenv("RUTA_DOCUMENTACION", str(tmp_path / "no-existe"))
    r = cliente.get("/documentacion")
    assert r.status_code == 200
    assert r.json() == {
        "version": "", "descargado": "", "textos": [], "firmas": [],
    }


def test_una_alerta_se_explica_y_la_lista_lo_muestra(limpio):
    r = cliente.post("/alertas/A-001/explicacion")
    assert r.status_code == 200
    assert r.json() == {
        "explicacion": "Mira el trafico.",
        "documentacion": ["suricata-http-uri.txt"],
        "version": "prueba",
    }
    alertas = {a["id"]: a for a in cliente.get("/alertas").json()}
    assert alertas["A-001"]["explicacion"] == r.json()
    assert alertas["A-005"]["explicacion"] is None
    # Explicar una alerta no la analiza ni propone un bloqueo.
    assert alertas["A-001"]["analisis"] is None
    assert alertas["A-001"]["bloqueo"] is None


def test_explicar_una_alerta_que_no_existe_responde_404(limpio):
    r = cliente.post("/alertas/A-999/explicacion")
    assert r.status_code == 404
    assert r.json()["codigo"] == "no_encontrado"


def test_explicar_con_un_identificador_mal_formado_responde_422(limpio):
    assert cliente.post("/alertas/1/explicacion").status_code == 422


def test_una_firma_sin_documentacion_responde_404_y_dice_como_bajarla(limpio):
    r = cliente.post("/alertas/A-009/explicacion")
    assert r.status_code == 404
    assert "descargar_documentacion.py" in r.json()["mensaje"]


def test_si_el_modelo_no_responde_la_explicacion_da_503(limpio, monkeypatch):
    class SinModelo:
        def generar(self, prompt):
            raise cadena.ModeloNoDisponible("Gemini no respondio.")

    monkeypatch.setattr(cadena, "ModeloGemini", SinModelo)
    r = cliente.post("/alertas/A-001/explicacion")
    assert r.status_code == 503
    assert r.json()["codigo"] == "modelo_no_disponible"


def test_una_explicacion_que_no_cita_la_documentacion_da_502(
    limpio, monkeypatch
):
    class SinCita:
        def generar(self, prompt):
            return json.dumps({"explicacion": "Mira.", "documentacion": []})

    monkeypatch.setattr(cadena, "ModeloGemini", SinCita)
    r = cliente.post("/alertas/A-001/explicacion")
    assert r.status_code == 502
    assert r.json()["codigo"] == "respuesta_del_modelo_invalida"


def test_una_explicacion_que_no_se_mostro_se_pide_otra_vez(
    limpio, monkeypatch
):
    textos = ["La regla mira el puerto 4444.", "Mira el trafico."]
    pedidas = []

    class ModeloQueCorrige:
        def generar(self, prompt):
            pedidas.append(prompt)
            archivo = prompt.split("Archivo: ")[1].splitlines()[0]
            texto = textos[min(len(pedidas), len(textos)) - 1]
            return json.dumps(
                {"explicacion": texto, "documentacion": [archivo]}
            )

    monkeypatch.setattr(cadena, "ModeloGemini", ModeloQueCorrige)
    primera = cliente.post("/alertas/A-001/explicacion").json()
    assert primera["explicacion"] == cadena.EXPLICACION_SIN_RESPALDO
    assert primera["documentacion"] == []
    segunda = cliente.post("/alertas/A-001/explicacion").json()
    assert segunda["explicacion"] == "Mira el trafico."
    assert segunda["documentacion"] == ["suricata-http-uri.txt"]
    # La explicación que ya se muestra no se vuelve a pedir.
    tercera = cliente.post("/alertas/A-001/explicacion").json()
    assert tercera == segunda
    assert len(pedidas) == 2


def test_la_pagina_deja_pedir_otra_vez_una_explicacion(interfaz):
    assert "Pedir la explicación otra vez" in interfaz.PAGINA


def test_al_pasar_a_automatico_el_bloqueo_pendiente_lo_aprueba_el_agente(
    limpio, monkeypatch
):
    propuesta = {
        "gravedad": "alta",
        "accion": "bloquear",
        "resumen": "Acceso al panel.",
        "fuentes": ["P-01.md"],
    }
    monkeypatch.setattr(agente, "PROPUESTAS", {"A-001": propuesta})
    assert cliente.post("/alertas/A-001/analisis").status_code == 200
    pendiente = cliente.get("/alertas/A-001/decision").json()
    assert pendiente["estado"] == "pendiente"
    r = cliente.put("/modo", json={"modo": "automatico"})
    assert r.status_code == 200
    bloqueo = cliente.get("/alertas/A-001/decision").json()
    assert bloqueo["estado"] == "aprobado"
    assert bloqueo["decidido_por"] == "agente"
    assert bloqueo["modo"] == "automatico"
    respuestas = cliente.get("/respuestas").json()
    assert [(r["tipo"], r["decidido_por"]) for r in respuestas] == [
        ("bloqueo", "agente"),
        ("modo", "persona"),
    ]


def test_la_lista_dice_a_cual_es_igual_una_alerta_que_no_se_analizo(limpio):
    logica.OMITIDAS["A-002"] = "A-001"
    alertas = {a["id"]: a for a in cliente.get("/alertas").json()}
    assert alertas["A-002"]["igual_a"] == "A-001"
    assert alertas["A-001"]["igual_a"] is None


def test_la_pagina_avisa_que_el_agente_aplica_lo_que_esperaba(interfaz):
    assert "también los que ya esperaban" in interfaz.PAGINA


def test_la_pagina_dice_por_que_una_alerta_igual_no_se_analizo(interfaz):
    assert "no la analizó de nuevo" in interfaz.PAGINA


def test_la_pagina_tiene_sus_cuatro_partes(interfaz):
    for titulo in (
        "¿Quién decide los bloqueos?",
        "Esperan tu decisión",
        "Respuestas",
        "Alertas",
    ):
        assert titulo in interfaz.PAGINA


def test_la_interfaz_pide_cada_cosa_a_la_operacion_que_corresponde(
    interfaz, monkeypatch
):
    pedidos = []

    def pedir(metodo, ruta, cuerpo=None):
        pedidos.append((metodo, ruta, cuerpo))
        return {}

    monkeypatch.setattr(interfaz, "pedir", pedir)
    interfaz.modo()
    interfaz.cambiar_modo("automatico")
    interfaz.respuestas()
    interfaz.documentacion()
    interfaz.explicar("A-001")
    assert pedidos == [
        ("GET", "/modo", None),
        ("PUT", "/modo", {"modo": "automatico"}),
        ("GET", "/respuestas", None),
        ("GET", "/documentacion", None),
        ("POST", "/alertas/A-001/explicacion", None),
    ]

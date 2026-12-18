"""Pruebas parciales del registro de la prueba de transferencia.

Usan pasadas y observaciones de ejemplo escritas aquí, que no son las de
ninguna sesión: así las funciones se prueban aunque el registro esté vacío.
"""
import registrar_transferencia as reg
import transferencia as t
import verificar_transferencia as v

PASADAS = [
    {"numero": 1, "minutos": 40, "preguntas_al_autor": 1,
     "llego_a_respuesta": True},
    {"numero": 2, "minutos": 20, "preguntas_al_autor": 0,
     "llego_a_respuesta": True},
]
OBSERVACIONES = [
    {
        "id": "T-01",
        "pasada": 1,
        "momento": "usar la API",
        "que_paso": "Texto de ejemplo.",
        "pregunto": True,
        "causa": "documentacion",
        "arreglo": "Texto de ejemplo.",
        "verificacion": ("README.md", "Analista de alertas"),
        "estado": "resuelta",
    },
    {
        "id": "T-02",
        "pasada": 1,
        "momento": "usar la API",
        "que_paso": "Texto de ejemplo.",
        "pregunto": False,
        "causa": "producto",
        "arreglo": "Texto de ejemplo.",
        "ref": "LIM-01",
        "estado": "declarada",
    },
]


def poner_datos(monkeypatch, pasadas=PASADAS, observaciones=OBSERVACIONES):
    """Deja en el registro los datos de ejemplo mientras dura la prueba."""
    monkeypatch.setattr(t, "PASADAS", pasadas)
    monkeypatch.setattr(t, "OBSERVACIONES", observaciones)


def test_la_meta_exige_tiempo_y_cero_preguntas():
    buena = {"llego_a_respuesta": True, "minutos": 30,
             "preguntas_al_autor": 0}
    assert reg.cumple(buena)
    assert not reg.cumple({**buena, "minutos": 31})
    assert not reg.cumple({**buena, "preguntas_al_autor": 1})
    assert not reg.cumple({**buena, "llego_a_respuesta": False})


def test_las_preguntas_de_cada_pasada_coinciden(monkeypatch):
    poner_datos(monkeypatch)
    ok, _ = v.preguntas_coherentes()
    assert ok


def test_una_pregunta_de_mas_se_detecta(monkeypatch):
    pasadas = [dict(PASADAS[0], preguntas_al_autor=5), PASADAS[1]]
    poner_datos(monkeypatch, pasadas=pasadas)
    ok, evidencia = v.preguntas_coherentes()
    assert not ok
    assert "pasada 1" in evidencia


def test_un_producto_sin_limitacion_no_pasa(monkeypatch):
    malo = dict(OBSERVACIONES[1], ref="pendiente")
    poner_datos(monkeypatch, observaciones=[malo])
    ok, evidencia = v.productos_declarados()
    assert not ok
    assert "T-02" in evidencia


def test_la_huella_cambia_si_cambia_una_observacion(monkeypatch):
    poner_datos(monkeypatch)
    antes = reg.huella()
    cambiada = [dict(OBSERVACIONES[0], que_paso="otra cosa")]
    poner_datos(monkeypatch, observaciones=cambiada)
    assert reg.huella() != antes


def test_sin_pasadas_la_meta_no_se_da_por_cumplida(monkeypatch):
    poner_datos(monkeypatch, pasadas=[], observaciones=[])
    ok, evidencia = v.meta_cumplida()
    assert not ok
    assert "ninguna pasada" in evidencia

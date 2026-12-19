"""Pruebas del verificador del Gate 3 (verificar_gate3.py y rubrica_gate3.py).

No ejecutan ninguna fuente: prueban las funciones puras con resultados
inventados, la nota, que la rubrica y las fuentes cuadren y la espera entre
las fuentes que consultan a Gemini.
"""
from pathlib import Path

import rubrica_gate3 as r
import verificar_gate3 as g


def fuentes_de_la_rubrica():
    nombres = set()
    for c in r.CRITERIOS:
        nombres |= set(c["fuentes"])
    for nc in r.NO_COMPENSABLES:
        nombres |= set(nc["fuentes"])
    return nombres


def perfectos():
    return {f: (1, 1) for f in fuentes_de_la_rubrica()}


def test_los_pesos_suman_cien():
    assert sum(c["peso"] for c in r.CRITERIOS) == 100


def test_la_rubrica_y_los_comandos_nombran_las_mismas_fuentes():
    assert fuentes_de_la_rubrica() == set(g.FUENTES)


def test_cada_comando_apunta_a_archivos_que_existen():
    for orden, _ in g.FUENTES.values():
        for parte in orden:
            if isinstance(parte, str) and parte.endswith(".py"):
                assert Path(parte).is_file(), parte


def test_un_proyecto_perfecto_da_cien():
    filas = g.puntuar(perfectos())
    assert round(sum(p for _, p, _ in filas)) == 100


def test_una_fuente_a_medias_resta_solo_su_parte():
    resultados = perfectos()
    resultados["readme"] = (4, 8)
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert por_id["C7"] == 5 * (0.5 + 1) / 2
    assert por_id["C1"] == 10


def test_un_criterio_sin_evidencia_vale_cero():
    resultados = {
        f: v for f, v in perfectos().items()
        if f not in ("readme", "transferencia")
    }
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert por_id["C7"] == 0


def test_un_secreto_expuesto_no_se_compensa_con_el_resto():
    resultados = perfectos()
    resultados["secretos"] = (4, 5)
    fallan = g.no_compensables_que_fallan(resultados)
    assert [nc["id"] for nc, _ in fallan] == ["NC-4"]
    assert g.decidir(95.0, fallan, [])[0] == "NO APRUEBA"


def test_sin_evidencia_de_un_no_compensable_tambien_falla():
    resultados = perfectos()
    del resultados["servicio"]
    fallan = g.no_compensables_que_fallan(resultados)
    assert "NC-2" in [nc["id"] for nc, _ in fallan]
    # Lo que solo confirma el evaluador no lo decide ningun programa.
    assert "NC-3" not in [nc["id"] for nc, _ in fallan]
    assert [i for i, _ in g.confirma_el_evaluador()] == ["NC-3", "NC-4"]


def test_la_nota_sigue_la_escala():
    assert g.nota(r.UMBRAL) == 4.0
    assert g.nota(100) == 7.0
    assert g.nota(0) == 1.0


def test_las_fuentes_que_consultan_existen_y_caben_en_la_ventana():
    assert set(g.CONSULTAS) <= set(g.FUENTES)
    assert max(g.CONSULTAS.values()) <= g.TOPE_DE_CONSULTAS


def test_si_caben_las_consultas_no_se_espera():
    # La ventana es de 60 segundos y caben 10 consultas.
    assert (g.VENTANA, g.TOPE_DE_CONSULTAS) == (60, 10)
    assert g.segundos_de_espera([], 8, ahora=100) == 0
    assert g.segundos_de_espera([(90, 2)], 8, ahora=100) == 0


def test_si_no_caben_se_espera_a_que_salgan_de_la_ventana():
    # Ocho consultas hace 10 s: para cinco mas faltan los otros 50 s.
    assert g.segundos_de_espera([(90, 8)], 5, ahora=100) == 50
    # Con dos grupos basta con que salga el mas antiguo.
    assert g.segundos_de_espera([(60, 5), (90, 4)], 5, ahora=100) == 20
    # Si no basta, se espera tambien al segundo.
    assert g.segundos_de_espera([(60, 5), (90, 4)], 8, ahora=100) == 50


def test_lo_que_salio_de_la_ventana_no_cuenta():
    assert g.segundos_de_espera([(10, 10)], 10, ahora=100) == 0

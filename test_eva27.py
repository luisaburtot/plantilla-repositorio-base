"""Pruebas del registro de prompts, del grafo de supervisión y de la matriz de riesgos.

Ejecutar con: pytest test_eva27.py -v
"""
import contextlib
import io

from langgraph.types import Command

with contextlib.redirect_stdout(io.StringIO()):  # importar sin imprimir la matriz
    import matriz_riesgos as mr
from grafo_supervision import HUELLA_NUEVA, app_despliegue
from registro_prompts import registro


# 1. Dos versiones reales: huellas distintas y ultima() devuelve la más reciente
def test_registro_de_prompts():
    v1, v2 = registro.versiones
    assert v1["huella"] != v2["huella"]
    assert registro.ultima("prompt_rag")["huella"] == v2["huella"]
    # la huella escrita a mano en grafo_supervision.py es la de la última versión
    assert v2["huella"] == HUELLA_NUEVA


# 2 y 3. Sin reanudar trae "__interrupt__"; con resume=True se aplica
def test_aprobacion():
    config = {"configurable": {"thread_id": "test-aprobacion"}}
    r = app_despliegue.invoke({"huella_nueva": HUELLA_NUEVA, "aprobado": False}, config=config)
    assert "__interrupt__" in r
    r = app_despliegue.invoke(Command(resume=True), config=config)
    assert "__interrupt__" not in r
    assert r["aprobado"] is True


# 4. Otro thread_id con resume=False corre el camino de rechazo
def test_rechazo():
    config = {"configurable": {"thread_id": "test-rechazo"}}
    app_despliegue.invoke({"huella_nueva": HUELLA_NUEVA, "aprobado": False}, config=config)
    r = app_despliegue.invoke(Command(resume=False), config=config)
    assert r["aprobado"] is False


# 5. Al menos 5 riesgos, al menos un ALTO o CRITICO, y no todos en la misma categoría
def test_matriz_tiene_alto_o_critico():
    categorias = [r["categoria"] for r in mr.mis_riesgos]
    assert len(mr.mis_riesgos) >= 5
    assert any(c in ("ALTO", "CRITICO") for c in categorias)
    assert len(set(categorias)) > 1


# 6. esta_en_el_limite identifica filas a revisar (y el contraste 1x1 no sale marcado)
def test_filas_al_limite():
    assert any(r["al_limite"] for r in mr.mis_riesgos)
    assert mr.esta_en_el_limite(1, 1) is False


# Al menos dos mitigaciones apuntan a un bloque ya construido
def test_mitigaciones_con_numero_de_bloque():
    con_bloque = [r for r in mr.mis_riesgos if "Bloque" in r["mitigacion"]]
    assert len(con_bloque) >= 2

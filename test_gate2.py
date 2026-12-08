"""Pruebas de los cuatro criterios no compensables, contra el servicio real.

  test_1  el servicio responde sin dejar escapar excepciones
  test_2  la respuesta nombra la fuente que la respalda
  test_3  los logs no contienen la consulta ni el dato sensible
  test_4  el punto de supervisión se pausa y se reanuda con una decisión

Las pruebas 1 a 3 llaman a la API real de Gemini (una consulta por prueba):
necesitan GEMINI_API_KEY en .env y el índice en vectorstore/.

Uso: python -m pytest test_gate2.py -v
"""
import logging

# Dato sensible de prueba que NUNCA debe aparecer en los logs
CORREO = "ana.perez@example.com"
# Pregunta sobre el corpus indexado, con el dato sensible incluido
PREGUNTA = "Que hace el cliente si una llamada tarda demasiado? Mi correo es " + CORREO

# ===== ADAPTA ESTA SECCION A TU PROYECTO =====


def ejecutar_servicio(pregunta):
    """Corre el flujo completo de servicio_rag.py y devuelve (respuesta, fuentes)."""
    from servicio_rag import ejecutar
    resultado = ejecutar(pregunta)
    return resultado["respuesta"], resultado["fuentes"]


def crear_supervision():
    """Devuelve el grafo de supervisión ya compilado con checkpointer y su estado inicial."""
    from grafo_supervision import HUELLA_NUEVA, app_despliegue
    return app_despliegue, {"huella_nueva": HUELLA_NUEVA, "aprobado": False}

# ===== FIN DE LA SECCION A ADAPTAR =====


def test_1_pipeline_sin_excepciones():
    respuesta, _ = ejecutar_servicio(PREGUNTA)
    assert respuesta.strip(), "el servicio devolvio una respuesta vacia"


def test_2_respuesta_cita_fuente():
    respuesta, fuentes = ejecutar_servicio(PREGUNTA)
    assert fuentes, "el servicio no devolvio ninguna fuente"
    assert any(f in respuesta for f in fuentes), "la respuesta no menciona su fuente"


def test_3_logs_sin_contenido_crudo(caplog):
    with caplog.at_level(logging.DEBUG):
        ejecutar_servicio(PREGUNTA)
    texto_logs = " ".join(r.getMessage() + " " + str(r.__dict__) for r in caplog.records)
    assert CORREO not in texto_logs, "un dato sensible aparece en los logs"
    assert PREGUNTA not in texto_logs, "la consulta completa aparece en los logs"


def test_4_supervision_pausa_y_reanuda():
    from langgraph.types import Command
    app, entrada = crear_supervision()
    config = {"configurable": {"thread_id": "test-gate2"}}
    pausado = app.invoke(entrada, config=config)
    assert "__interrupt__" in pausado, "el grafo no se detuvo en el punto de supervision"
    final = app.invoke(Command(resume=True), config=config)
    assert "__interrupt__" not in final, "el grafo sigue pausado despues de reanudar"
    assert final["aprobado"] is True, "la decision no quedo registrada"

"""Autoevaluación del Gate 2 con el promedio ponderado de la rúbrica.

Cada puntaje (0-100) es una estimación propia por dimensión, con la evidencia
que la respalda al lado. Los cuatro criterios no compensables se confirman por
separado: si cualquiera es False, el Gate no se aprueba aunque el promedio
supere el umbral.

Uso: python autoevaluacion_gate2.py
"""


def promedio_ponderado(puntajes, pesos):
    """Suma de cada puntaje multiplicado por el peso de su dimensión."""
    return sum(puntajes[d] * pesos[d] for d in pesos)


pesos = {
    "pipeline_funcional": 0.25, "recuperacion_citacion": 0.15,
    "costo_latencia": 0.10, "personalizacion": 0.15,
    "observabilidad": 0.15, "seguridad_gobernanza": 0.20,
}

mi_puntaje = {
    # servicio_rag.py corre de punta a punta con la API real (codigo de salida 0),
    # con indice persistido e indexacion incremental; el corpus es chico (5 docs)
    "pipeline_funcional": 90,
    # recall 1.000 y precision 0.296 con k=3 (resultados_evaluacion.txt); cada
    # respuesta termina con "Fuentes: docN.md"
    "recuperacion_citacion": 85,
    # 4 corridas reales en registros_latencia_costo.jsonl y tiempos/tokens por
    # consulta en el log consumo_llm del servicio
    "costo_latencia": 85,
    # decision_personalizacion.md con evidencia real (muestra de 20 respuestas)
    "personalizacion": 85,
    # logs JSON con trace_id en cada etapa, consumo por consulta y sin contenido crudo
    "observabilidad": 90,
    # filtro de inyeccion conectado al servicio, prompts versionados, supervision
    # humana corriendo y matriz con 7 riesgos; el filtro no cubre enrutamiento.py
    "seguridad_gobernanza": 85,
}

# Confirmados con python -m pytest test_gate2.py -v (4 passed) y la corrida real
no_compensables = {
    "pipeline_corre_de_punta_a_punta": True,   # test_1 y codigo de salida 0
    "respuestas_citan_fuente": True,           # test_2: "Fuentes: doc0.md"
    "logs_sin_contenido_crudo": True,          # test_3: ni el correo ni la pregunta
    "supervision_humana_funciona": True,       # test_4 y la aprobacion en consola
}

if any(v is None for v in list(mi_puntaje.values()) + list(no_compensables.values())):
    raise SystemExit("Completa todos los puntajes y los cuatro criterios antes de continuar.")

promedio = promedio_ponderado(mi_puntaje, pesos)
todos_los_no_compensables_ok = all(no_compensables.values())
print(f"promedio: {promedio:.1f}, no compensables OK? {todos_los_no_compensables_ok}")
print("listo para entregar?", promedio >= 80 and todos_los_no_compensables_ok)

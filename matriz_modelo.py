"""Matriz de Pruebas del caso modelo: nueve escenarios.

Cada escenario declara la peticion, lo que se espera y que requisito
o criterio de la ficha cubre. Se ejecuta con ejecutar_matriz.py.

La clave "antes" trae las peticiones que dejan el servicio en la
situacion del escenario. Los nueve usan el modo de decision supervisado.
Tres piden un analisis, que redacta Gemini: de su respuesta se comprueban
la accion y las fuentes, no las palabras del resumen.
"""

# Identificador A-001 con las cifras de ancho completo.
ANCHO_COMPLETO = "A-\uff10\uff10\uff11"

MATRIZ = [
    {
        "id": "MP-01",
        "tipo": "valido",
        "escenario": "lista de las alertas de prueba",
        "peticion": {"metodo": "GET", "ruta": "/alertas"},
        "esperado": {
            "estado": 200,
            "contiene": ['"id":"A-001"', '"id":"A-010"'],
        },
        "cubre": ["RF-01", "CA-01"],
    },
    {
        "id": "MP-02",
        "tipo": "valido",
        "escenario": "analisis que cita su procedimiento",
        "peticion": {"metodo": "POST", "ruta": "/alertas/A-001/analisis"},
        "esperado": {
            "estado": 200,
            "contiene": ['"accion":"bloquear"'],
            "fuentes": ["P-01.md"],
        },
        "cubre": ["RF-02", "CA-03", "CA-04"],
    },
    {
        "id": "MP-03",
        "tipo": "valido",
        "escenario": "una persona aprueba el bloqueo pendiente",
        "antes": [{"metodo": "POST", "ruta": "/alertas/A-002/analisis"}],
        "peticion": {
            "metodo": "POST",
            "ruta": "/alertas/A-002/decision",
            "json": {"decision": "aprobar"},
        },
        "esperado": {
            "estado": 200,
            "contiene": [
                '"estado":"aprobado"',
                '"decidido_por":"persona"',
                '"vence_en":60',
            ],
        },
        "cubre": ["RF-03", "RF-05", "CA-07", "CA-11"],
    },
    {
        "id": "MP-04",
        "tipo": "invalido",
        "escenario": "decision vacia",
        "peticion": {
            "metodo": "POST",
            "ruta": "/alertas/A-003/decision",
            "json": {"decision": ""},
        },
        "esperado": {"estado": 422, "contiene": ["entrada_invalida"]},
        "cubre": ["RF-03"],
    },
    {
        "id": "MP-05",
        "tipo": "invalido",
        "escenario": "identificador de alerta mal formado",
        "peticion": {"metodo": "POST", "ruta": "/alertas/ABC/analisis"},
        "esperado": {"estado": 422, "contiene": ["alerta_id"]},
        "cubre": ["RF-02"],
    },
    {
        "id": "MP-06",
        "tipo": "borde",
        "escenario": "ultima alerta de la lista, de una firma sin "
        "procedimiento",
        "peticion": {"metodo": "POST", "ruta": "/alertas/A-010/analisis"},
        "esperado": {
            "estado": 200,
            "contiene": ['"accion":"escalar"'],
            "fuentes": [],
        },
        "cubre": ["RF-02", "CA-05"],
    },
    {
        "id": "MP-07",
        "tipo": "borde",
        "escenario": "identificador con cifras de ancho completo",
        "peticion": {
            "metodo": "POST",
            "ruta": f"/alertas/{ANCHO_COMPLETO}/analisis",
        },
        "esperado": {"estado": 422, "contiene": ["alerta_id"]},
        "cubre": ["RF-02"],
        "hallazgo": {
            "clasificacion": "defecto",
            "decision": "corregido: el patron del identificador solo "
            "admite las cifras del 0 al 9",
        },
    },
    {
        "id": "MP-08",
        "tipo": "borde",
        "escenario": "lista filtrada por ruta de triaje",
        "peticion": {"metodo": "GET", "ruta": "/alertas?ruta=urgente"},
        "esperado": {
            "estado": 200,
            "contiene": ['"ruta":"urgente"'],
            "no_contiene": ['"ruta":"normal"', '"ruta":"baja"'],
        },
        "cubre": ["RF-01", "RF-07"],
        "hallazgo": {
            "clasificacion": "limitacion",
            "decision": "declarada: el filtro por ruta de triaje no esta "
            "construido y el parametro se ignora",
        },
    },
    {
        "id": "MP-09",
        "tipo": "borde",
        "escenario": "identificador de alerta en minusculas",
        "peticion": {"metodo": "POST", "ruta": "/alertas/a-001/analisis"},
        "esperado": {"estado": 422, "contiene": ["alerta_id"]},
        "cubre": ["RF-02"],
        "hallazgo": {
            "clasificacion": "expectativa",
            "decision": "el formato exigido es A-000 con la letra en "
            "mayuscula; se corrige lo esperado, no el servicio",
        },
    },
]

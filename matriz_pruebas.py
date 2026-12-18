"""Mi Matriz de Pruebas: seis escenarios sobre el analista de alertas.

Cada escenario declara la peticion, lo que se espera y que requisito
o criterio de la ficha cubre. Se ejecuta con ejecutar_matriz.py.

La clave "antes" trae las peticiones que dejan el servicio en la
situacion del escenario, y "modo" el modo de decision que necesita. Dos
escenarios piden antes un analisis, que redacta Gemini.
"""

MATRIZ = [
    {
        "id": "MP-01",
        "tipo": "valido",
        "escenario": "en modo automatico el servicio aprueba el bloqueo "
        "autorizado",
        "modo": "automatico",
        "antes": [{"metodo": "POST", "ruta": "/alertas/A-001/analisis"}],
        "peticion": {"metodo": "GET", "ruta": "/alertas/A-001/decision"},
        "esperado": {
            "estado": 200,
            "contiene": [
                '"modo":"automatico"',
                '"estado":"aprobado"',
                '"decidido_por":"agente"',
                '"vence_en":60',
            ],
        },
        "cubre": ["RF-04", "RF-05", "CA-09", "CA-11"],
    },
    {
        "id": "MP-02",
        "tipo": "invalido",
        "escenario": "decision que empieza bien y sigue con otra palabra",
        "peticion": {
            "metodo": "POST",
            "ruta": "/alertas/A-002/decision",
            "json": {"decision": "aprobar todo"},
        },
        "esperado": {"estado": 422, "contiene": ["decision"]},
        "cubre": ["RF-03"],
    },
    {
        "id": "MP-03",
        "tipo": "borde",
        "escenario": "A-011, la primera alerta que no existe",
        "peticion": {"metodo": "POST", "ruta": "/alertas/A-011/analisis"},
        "esperado": {"estado": 404, "contiene": ["no_encontrado"]},
        "cubre": ["RF-02"],
    },
    {
        "id": "MP-04",
        "tipo": "borde",
        "escenario": "alerta de un ping, que no trae puertos",
        "peticion": {"metodo": "GET", "ruta": "/alertas"},
        "esperado": {
            "estado": 200,
            "contiene": [
                '"id":"A-005","firma":1000002,'
                '"nombre":"LAB sondeo con ping"',
                '"severidad":3,"origen":"172.31.250.10",'
                '"destino":"172.31.250.20","ruta":"baja"',
            ],
        },
        "cubre": ["RF-01", "CA-01"],
    },
    {
        "id": "MP-05",
        "tipo": "valido",
        "escenario": "decision con espacios sobrantes",
        "antes": [{"metodo": "POST", "ruta": "/alertas/A-003/analisis"}],
        "peticion": {
            "metodo": "POST",
            "ruta": "/alertas/A-003/decision",
            "json": {"decision": "  aprobar  "},
        },
        "esperado": {
            "estado": 200,
            "contiene": ['"estado":"aprobado"', '"decidido_por":"persona"'],
        },
        "cubre": ["RF-03", "CA-07"],
    },
    {
        "id": "MP-06",
        "tipo": "borde",
        "escenario": "una persona rechaza el bloqueo que aprobo el agente",
        "modo": "automatico",
        "antes": [{"metodo": "POST", "ruta": "/alertas/A-004/analisis"}],
        "peticion": {
            "metodo": "POST",
            "ruta": "/alertas/A-004/decision",
            "json": {"decision": "rechazar"},
        },
        "esperado": {
            "estado": 200,
            "contiene": [
                '"estado":"rechazado"',
                '"decidido_por":"persona"',
            ],
        },
        "cubre": ["RF-03", "RF-04"],
        "hallazgo": {
            "clasificacion": "limitacion",
            "decision": "declarada: una decision ya tomada no se cambia "
            "por la API; el bloqueo aprobado dura su plazo de 60 segundos",
        },
    },
]

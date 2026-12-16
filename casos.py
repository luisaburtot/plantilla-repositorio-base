"""Tabla de casos de prueba del servicio y la función que los ejecuta.

Cada caso es una petición con su expectativa: el estado HTTP y un fragmento
que debe aparecer en la respuesta. Los identificadores V- son casos válidos
y los I- son inválidos. Cuando un caso comprueba un criterio de aceptación
de la ficha, la descripción lo nombra (CA-01, CA-04...).

Los casos usan las alertas de prueba: A-001 es de la firma 1000001, con el
procedimiento P-01.md; A-005 es de la firma 1000002, con el procedimiento
P-02.md, cuyo bloqueo siempre espera a una persona; A-009 y A-010 son de la
firma 1000009, que no tiene procedimiento.

Se ejecutan en el orden de la lista: V-05 y V-06 necesitan el bloqueo que
deja propuesto V-04.

Los casos V-01, V-02 y V-04 piden un análisis, que el servicio encarga a
Gemini: necesitan la clave configurada y conexión a internet. La lista
NECESITAN_MODELO nombra esos casos y los dos que dependen de ellos.

La función ejecutar_caso, al final, envía un caso con cualquier cliente que
tenga el método request y lo da por cumplido si el estado coincide y el
fragmento aparece en la respuesta. Un caso con "contenido" manda ese texto
tal cual, para poder enviar un cuerpo que no es JSON válido.
"""

# Texto de 600 caracteres, para el caso de una decisión demasiado larga.
LARGA = "a" * 600

# Casos que no se cumplen si Gemini no responde.
NECESITAN_MODELO = ("V-01", "V-02", "V-04", "V-05", "V-06")

CASOS = [
    {"id": "V-01", "descripcion": "CA-04: analisis que cita su procedimiento",
     "metodo": "POST", "ruta": "/alertas/A-001/analisis",
     "estado": 200, "contiene": "P-01.md"},
    {"id": "V-02", "descripcion": "CA-05: firma sin procedimiento, se escala",
     "metodo": "POST", "ruta": "/alertas/A-009/analisis",
     "estado": 200, "contiene": '"fuentes":[]'},
    {"id": "V-03", "descripcion": "CA-01: lista de las alertas de prueba",
     "metodo": "GET", "ruta": "/alertas",
     "estado": 200, "contiene": '"id":"A-010"'},
    {"id": "V-04", "descripcion": "analisis que deja un bloqueo pendiente",
     "metodo": "POST", "ruta": "/alertas/A-005/analisis",
     "estado": 200, "contiene": "P-02.md"},
    {"id": "V-05", "descripcion": "una persona aprueba el bloqueo pendiente",
     "metodo": "POST", "ruta": "/alertas/A-005/decision",
     "json": {"decision": "aprobar"},
     "estado": 200, "contiene": '"decidido_por":"persona"'},
    {"id": "V-06", "descripcion": "CA-11: bloqueo aprobado, con su plazo",
     "metodo": "GET", "ruta": "/alertas/A-005/decision",
     "estado": 200, "contiene": '"vence_en":60'},
    {"id": "V-07", "descripcion": "comprobacion de salud",
     "metodo": "GET", "ruta": "/salud",
     "estado": 200, "contiene": "ok"},
    {"id": "I-01", "descripcion": "falta el campo decision",
     "metodo": "POST", "ruta": "/alertas/A-005/decision", "json": {},
     "estado": 422, "contiene": "entrada_invalida"},
    {"id": "I-02", "descripcion": "decision vacia",
     "metodo": "POST", "ruta": "/alertas/A-005/decision",
     "json": {"decision": ""},
     "estado": 422, "contiene": "should match pattern"},
    {"id": "I-03", "descripcion": "decision que no es aprobar ni rechazar",
     "metodo": "POST", "ruta": "/alertas/A-005/decision",
     "json": {"decision": "bloquear"},
     "estado": 422, "contiene": "should match pattern"},
    {"id": "I-04", "descripcion": "decision de 600 caracteres",
     "metodo": "POST", "ruta": "/alertas/A-005/decision",
     "json": {"decision": LARGA},
     "estado": 422, "contiene": "should match pattern"},
    {"id": "I-05", "descripcion": "decision con tipo incorrecto",
     "metodo": "POST", "ruta": "/alertas/A-005/decision",
     "json": {"decision": 123},
     "estado": 422, "contiene": "valid string"},
    {"id": "I-06", "descripcion": "cuerpo que no es JSON valido",
     "metodo": "POST", "ruta": "/alertas/A-005/decision",
     "contenido": '{"decision": ',
     "estado": 422, "contiene": "JSON decode error"},
    {"id": "I-07", "descripcion": "identificador de alerta mal formado",
     "metodo": "POST", "ruta": "/alertas/ABC/analisis",
     "estado": 422, "contiene": "alerta_id"},
    {"id": "I-08", "descripcion": "alerta que no existe",
     "metodo": "POST", "ruta": "/alertas/A-999/analisis",
     "estado": 404, "contiene": "no_encontrado"},
    {"id": "I-09", "descripcion": "alerta sin bloqueo propuesto",
     "metodo": "GET", "ruta": "/alertas/A-010/decision",
     "estado": 404, "contiene": "no_encontrado"},
    {"id": "I-10", "descripcion": "metodo no permitido",
     "metodo": "GET", "ruta": "/alertas/A-001/analisis",
     "estado": 405, "contiene": "metodo_no_permitido"},
    {"id": "I-11", "descripcion": "ruta que no existe",
     "metodo": "GET", "ruta": "/ruta-inexistente",
     "estado": 404, "contiene": "no_encontrado"},
]


def ejecutar_caso(cliente, caso):
    """Envia el caso con cualquier cliente que tenga .request()."""
    if "contenido" in caso:
        r = cliente.request(
            caso["metodo"],
            caso["ruta"],
            content=caso["contenido"],
            headers={"Content-Type": "application/json"},
        )
    else:
        r = cliente.request(
            caso["metodo"], caso["ruta"], json=caso.get("json")
        )
    ok = r.status_code == caso["estado"] and caso["contiene"] in r.text
    return ok, r.status_code, r.text

"""Ejemplos que ilustran la API. Se ejecutan al generar docs/api.md.

Cada ejemplo es una petición real: la respuesta que aparece en la
documentación es la que el servicio devuelve, no una que se escribió a
mano. "estado" es el estado HTTP que el ejemplo debe obtener: si obtiene
otro, el documento no se escribe.

Los ejemplos se ejecutan en el orden del documento y comparten lo ya
analizado: el análisis de una alerta deja el bloqueo que usan los ejemplos
de decisión. Los análisis los hace Gemini. La clave "entorno" trae las
variables con que se obtiene un ejemplo; None quiere decir que la variable
no está.
"""

EJEMPLOS = [
    {
        "id": "E-01",
        "titulo": "El servicio está listo",
        "metodo": "GET",
        "ruta": "/salud",
        "estado": 200,
    },
    {
        "id": "E-02",
        "titulo": "El servicio arranca sin la clave de Gemini",
        "metodo": "GET",
        "ruta": "/salud",
        "entorno": {"GEMINI_API_KEY": None},
        "estado": 200,
    },
    {
        "id": "E-03",
        "titulo": "Las alertas de prueba",
        "metodo": "GET",
        "ruta": "/alertas",
        "estado": 200,
    },
    {
        "id": "E-04",
        "titulo": "Una alerta con procedimiento",
        "metodo": "POST",
        "ruta": "/alertas/A-001/analisis",
        "estado": 200,
    },
    {
        "id": "E-05",
        "titulo": "Una alerta cuyo procedimiento pide la confirmación "
        "de una persona",
        "metodo": "POST",
        "ruta": "/alertas/A-005/analisis",
        "estado": 200,
    },
    {
        "id": "E-06",
        "titulo": "Una alerta cuya firma no tiene procedimiento",
        "metodo": "POST",
        "ruta": "/alertas/A-009/analisis",
        "estado": 200,
    },
    {
        "id": "E-07",
        "titulo": "Una alerta analizada en modo automático",
        "metodo": "POST",
        "ruta": "/alertas/A-002/analisis",
        "entorno": {"MODO_DECISION": "automatico"},
        "estado": 200,
    },
    {
        "id": "E-08",
        "titulo": "Una alerta que no existe",
        "metodo": "POST",
        "ruta": "/alertas/A-011/analisis",
        "estado": 404,
    },
    {
        "id": "E-09",
        "titulo": "Un identificador mal formado",
        "metodo": "POST",
        "ruta": "/alertas/1/analisis",
        "estado": 422,
    },
    {
        "id": "E-10",
        "titulo": "Un análisis sin la clave de Gemini",
        "metodo": "POST",
        "ruta": "/alertas/A-003/analisis",
        "entorno": {"GEMINI_API_KEY": None},
        "estado": 503,
    },
    {
        "id": "E-11",
        "titulo": "El bloqueo pendiente de la alerta de E-04",
        "metodo": "GET",
        "ruta": "/alertas/A-001/decision",
        "estado": 200,
    },
    {
        "id": "E-12",
        "titulo": "El bloqueo que el agente aprobó en E-07",
        "metodo": "GET",
        "ruta": "/alertas/A-002/decision",
        "estado": 200,
    },
    {
        "id": "E-13",
        "titulo": "Una persona aprueba el bloqueo pendiente",
        "metodo": "POST",
        "ruta": "/alertas/A-001/decision",
        "json": {"decision": "aprobar"},
        "estado": 200,
    },
    {
        "id": "E-14",
        "titulo": "Una persona rechaza el bloqueo de la alerta de E-05",
        "metodo": "POST",
        "ruta": "/alertas/A-005/decision",
        "json": {"decision": "rechazar"},
        "estado": 200,
    },
    {
        "id": "E-15",
        "titulo": "Una segunda decisión no cambia la primera",
        "metodo": "POST",
        "ruta": "/alertas/A-001/decision",
        "json": {"decision": "rechazar"},
        "estado": 200,
    },
    {
        "id": "E-16",
        "titulo": "Decidir antes de pedir el análisis",
        "metodo": "POST",
        "ruta": "/alertas/A-004/decision",
        "json": {"decision": "aprobar"},
        "estado": 404,
    },
    {
        "id": "E-17",
        "titulo": "Una decisión que no es aprobar ni rechazar",
        "metodo": "POST",
        "ruta": "/alertas/A-001/decision",
        "json": {"decision": "si"},
        "estado": 422,
    },
]

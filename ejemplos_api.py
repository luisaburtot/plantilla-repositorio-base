"""Ejemplos que ilustran la API. Se ejecutan al generar docs/api.md.

Cada ejemplo es una petición real: la respuesta que aparece en la
documentación es la que el servicio devuelve, no una que se escribió a
mano. "estado" es el estado HTTP que el ejemplo debe obtener: si obtiene
otro, el documento no se escribe.

Los ejemplos se ejecutan en el orden del documento y comparten lo ya
analizado: el análisis de una alerta deja el bloqueo que usan los ejemplos
de decisión. Los análisis y la explicación los hace Gemini. La clave
"entorno" trae las variables con que se obtiene un ejemplo; None quiere
decir que la variable no está.

Los ejemplos de la documentación de Suricata usan los fragmentos de prueba
del repositorio, para que salgan igual haya o no documentación descargada.
"""

# Carpeta con los fragmentos de prueba y una carpeta que no existe.
PRUEBA = "datos/documentacion_prueba"
SIN_DESCARGA = "datos/sin-descargar"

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
    {
        "id": "E-18",
        "titulo": "Una alerta explicada con los fragmentos de prueba",
        "metodo": "POST",
        "ruta": "/alertas/A-001/explicacion",
        "entorno": {"RUTA_DOCUMENTACION": PRUEBA},
        "estado": 200,
    },
    {
        "id": "E-19",
        "titulo": "Una alerta cuya firma no tiene documentación",
        "metodo": "POST",
        "ruta": "/alertas/A-009/explicacion",
        "entorno": {"RUTA_DOCUMENTACION": PRUEBA},
        "estado": 404,
    },
    {
        "id": "E-20",
        "titulo": "Explicar una alerta que no existe",
        "metodo": "POST",
        "ruta": "/alertas/A-011/explicacion",
        "entorno": {"RUTA_DOCUMENTACION": PRUEBA},
        "estado": 404,
    },
    {
        "id": "E-21",
        "titulo": "Explicar con un identificador mal formado",
        "metodo": "POST",
        "ruta": "/alertas/1/explicacion",
        "entorno": {"RUTA_DOCUMENTACION": PRUEBA},
        "estado": 422,
    },
    {
        "id": "E-22",
        "titulo": "Una explicación sin la clave de Gemini",
        "metodo": "POST",
        "ruta": "/alertas/A-005/explicacion",
        "entorno": {"RUTA_DOCUMENTACION": PRUEBA, "GEMINI_API_KEY": None},
        "estado": 503,
    },
    {
        "id": "E-23",
        "titulo": "Los fragmentos de prueba",
        "metodo": "GET",
        "ruta": "/documentacion",
        "entorno": {"RUTA_DOCUMENTACION": PRUEBA},
        "estado": 200,
    },
    {
        "id": "E-24",
        "titulo": "Sin documentación descargada",
        "metodo": "GET",
        "ruta": "/documentacion",
        "entorno": {"RUTA_DOCUMENTACION": SIN_DESCARGA},
        "estado": 200,
    },
    {
        "id": "E-25",
        "titulo": "El modo con que arrancó el servicio",
        "metodo": "GET",
        "ruta": "/modo",
        "estado": 200,
    },
    {
        "id": "E-26",
        "titulo": "Una persona deja que el agente decida",
        "metodo": "PUT",
        "ruta": "/modo",
        "json": {"modo": "automatico"},
        "estado": 200,
    },
    {
        "id": "E-27",
        "titulo": "Un modo que no existe",
        "metodo": "PUT",
        "ruta": "/modo",
        "json": {"modo": "manual"},
        "estado": 422,
    },
    {
        "id": "E-28",
        "titulo": "Una persona vuelve a decidir ella",
        "metodo": "PUT",
        "ruta": "/modo",
        "json": {"modo": "supervisado"},
        "estado": 200,
    },
    {
        "id": "E-29",
        "titulo": "Lo decidido en los ejemplos anteriores",
        "metodo": "GET",
        "ruta": "/respuestas",
        "estado": 200,
    },
]

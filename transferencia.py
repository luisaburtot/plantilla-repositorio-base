"""Registro de la prueba de transferencia.

Quien hace la prueba pone el proyecto en marcha usando solo el README y
docs/api.md, sobre un clon limpio y sin mirar el código. Aquí se anota lo
que pasó, no lo que se quiso decir. La prueba se hace como autoevaluación:
el lector es el propio autor.
"""

LECTOR = "el propio autor, en autoevaluación, en Linux Mint"
META = {"minutos": 30, "preguntas": 0}
CAUSAS = ("documentacion", "entorno", "expectativa", "producto")
ESTADOS = ("resuelta", "declarada")

# Una entrada por pasada. "llego_a_respuesta" dice si la pasada obtuvo un
# análisis del servicio. En una autoevaluación, una pregunta al autor es
# cada vez que hizo falta mirar el código o algo fuera del README y de
# docs/api.md, o pedir ayuda a quien escribió los documentos.
# La pasada 1 se cerró a mano, porque la ventana de la sesión se cerró
# antes de tiempo: sus minutos van del clon a la última petición que
# recibió la API.
PASADAS = [
    {"numero": 1, "minutos": 32, "preguntas_al_autor": 3,
     "llego_a_respuesta": False},
]

# Una entrada por observación. Las de causa "documentacion", "entorno" o
# "expectativa" llevan "verificacion": el archivo y la frase que deben
# aparecer cuando el arreglo esté hecho. Las de causa "producto" llevan
# "ref", la limitación de docs/limitaciones.md que las declara.
OBSERVACIONES = [
    {
        "id": "T-01",
        "pasada": 1,
        "momento": "empezar",
        "que_paso": "Con el proyecto recién clonado pasó 12 minutos sin "
        "escribir ningún comando del proyecto. Escribió \"sigue\" y "
        "recibió \"command not found\". Preguntó al autor qué tenía que "
        "hacer.",
        "pregunto": True,
        "causa": "documentacion",
        "arreglo": "Sección \"Inicio rápido\" al principio del README: "
        "los pasos en orden, cada uno con el comando que se copia.",
        "verificacion": ("README.md", "## Inicio rápido"),
        "estado": "resuelta",
    },
    {
        "id": "T-02",
        "pasada": 1,
        "momento": "empezar",
        "que_paso": "Pidió al autor los comandos exactos de las cinco "
        "tareas, y el autor se los dictó.",
        "pregunto": True,
        "causa": "documentacion",
        "arreglo": "El inicio rápido trae los comandos exactos para "
        "arrancar, comprobar, pedir un análisis y consultar su bloqueo, "
        "y una tabla con lo que debe responder cada alerta de prueba.",
        "verificacion": (
            "README.md", "Esto es lo que debe responder cada",
        ),
        "estado": "resuelta",
    },
    {
        "id": "T-03",
        "pasada": 1,
        "momento": "pedir un análisis",
        "que_paso": "Pegó los comandos que le dictó el autor en otra "
        "terminal, donde no existía la ayuda de la sesión que escribe la "
        "clave, y levantó la solución con el .env recién copiado del "
        "ejemplo. /salud respondió \"sin clave\" y los análisis "
        "respondieron 503: \"Falta la variable de entorno "
        "GEMINI_API_KEY\". No siguió y envió la salida al autor.",
        "pregunto": True,
        "causa": "entorno",
        "arreglo": "El inicio rápido dice cómo escribir la clave a mano, "
        "con un editor, y qué hacer si /salud dice \"sin clave\": "
        "escribirla y repetir el paso que levanta la solución.",
        "verificacion": (
            "README.md",
            "falta el paso 2: escribe la clave y repite el paso 3",
        ),
        "estado": "resuelta",
    },
]

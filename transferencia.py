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
# recibió la API. La pasada 2 se cerró sola, porque la ventana de la sesión
# se cerró en el paso 2 del inicio rápido: sus minutos van del clon al
# cierre de la ventana. En ella la clave la escribió la propia sesión en
# el .env de la copia, sin mostrarla. La pasada 3 se cerró con la orden de
# la sesión, después del paso 6: sus minutos van del clon a ese cierre, y
# la clave también la escribió la sesión.
PASADAS = [
    {"numero": 1, "minutos": 32, "preguntas_al_autor": 3,
     "llego_a_respuesta": False},
    {"numero": 2, "minutos": 10, "preguntas_al_autor": 2,
     "llego_a_respuesta": False},
    {"numero": 3, "minutos": 2, "preguntas_al_autor": 0,
     "llego_a_respuesta": True},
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
    {
        "id": "T-04",
        "pasada": 2,
        "momento": "empezar",
        "que_paso": "Con la sesión recién abierta, pidió al autor que le "
        "dijera qué escribir en la terminal. El autor no dictó los "
        "comandos: respondió que estaban en el inicio rápido del README. "
        "Pasaron siete minutos y medio hasta la primera línea, y las dos "
        "primeras, \"P-01\" y \"P-02\", no eran comandos.",
        "pregunto": True,
        "causa": "expectativa",
        "arreglo": "El inicio rápido aclara que todo lo que hay que "
        "escribir en la terminal está en sus pasos y que no hace falta "
        "pedir ningún otro dato.",
        "verificacion": (
            "README.md",
            "Todo lo que hay que escribir en la terminal está en estos pasos",
        ),
        "estado": "resuelta",
    },
    {
        "id": "T-05",
        "pasada": 2,
        "momento": "empezar",
        "que_paso": "Insistió en que el autor especificara qué comandos. "
        "El autor le indicó cuáles eran, sin escribirlos: los recuadros "
        "del inicio rápido, en orden, menos el del editor, y al final el "
        "de la alerta que no existe.",
        "pregunto": True,
        "causa": "expectativa",
        "arreglo": "El inicio rápido dice que sus pasos se hacen en "
        "orden, del 1 al 6, copiando el comando de cada uno.",
        "verificacion": ("README.md", "Se hacen en orden, del 1 al 6"),
        "estado": "resuelta",
    },
    {
        "id": "T-06",
        "pasada": 2,
        "momento": "crear el archivo de configuración",
        "que_paso": "Al pegar el primer comando entraron caracteres de "
        "más delante y detrás, y la terminal respondió que no era un "
        "comando. Lo pegó otra vez, cinco segundos después, y funcionó.",
        "pregunto": False,
        "causa": "entorno",
        "arreglo": "El inicio rápido dice con qué teclas se pega en las "
        "terminales de Linux.",
        "verificacion": ("README.md", "se pega con Ctrl+Shift+V"),
        "estado": "resuelta",
    },
    {
        "id": "T-07",
        "pasada": 2,
        "momento": "escribir la clave",
        "que_paso": "Abrió el archivo .env con el editor, como dice el "
        "paso 2, cuando la sesión ya había escrito la clave. A los 34 "
        "segundos la ventana de la sesión se cerró con el editor abierto "
        "y la pasada quedó sin terminar.",
        "pregunto": False,
        "causa": "entorno",
        "arreglo": "El paso 2 dice que no hace falta si el archivo ya "
        "tiene la clave.",
        "verificacion": (
            "README.md",
            "Si el archivo ya tiene la clave, este paso no hace falta",
        ),
        "estado": "resuelta",
    },
    {
        "id": "T-08",
        "pasada": 3,
        "momento": "cerrar",
        "que_paso": "Hizo los seis pasos numerados del inicio rápido y "
        "cerró la pasada. No pidió el análisis de una alerta que no "
        "existe ni el de otras dos alertas, que el README traía después "
        "de los pasos, sin número. La sesión le avisó de lo que faltaba "
        "y confirmó el cierre.",
        "pregunto": False,
        "causa": "documentacion",
        "arreglo": "El inicio rápido presenta lo que viene después del "
        "paso 6 como dos pruebas más: analizar otra alerta y pedir una "
        "que no existe.",
        "verificacion": ("README.md", "Quedan dos pruebas más, para seguir"),
        "estado": "resuelta",
    },
]

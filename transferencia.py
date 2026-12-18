"""Registro de la prueba de transferencia.

Quien hace la prueba pone el proyecto en marcha usando solo el README y
docs/api.md, sobre un clon limpio y sin mirar el código. Aquí se anota lo
que pasó, no lo que se quiso decir. La prueba se hace como autoevaluación:
el lector es el propio autor.

La sesión todavía no se hizo: las listas de pasadas y de observaciones
están vacías y el verificador lo dice.
"""

LECTOR = "pendiente: la sesion todavia no se hizo"
META = {"minutos": 30, "preguntas": 0}
CAUSAS = ("documentacion", "entorno", "expectativa", "producto")
ESTADOS = ("resuelta", "declarada")

# Una entrada por pasada, con esta forma:
#   {"numero": 1, "minutos": 34, "preguntas_al_autor": 2,
#    "llego_a_respuesta": True},
# En una autoevaluación, una pregunta al autor es cada vez que hizo falta
# mirar el código o algo fuera del README y de docs/api.md.
PASADAS = []

# Una entrada por observación. Las de causa "documentacion", "entorno" o
# "expectativa" llevan "verificacion": el archivo y la frase que deben
# aparecer cuando el arreglo esté hecho. Las de causa "producto" llevan
# "ref", la limitación de docs/limitaciones.md que las declara. Forma:
#   {
#       "id": "T-01",
#       "pasada": 1,
#       "momento": "usar la API",
#       "que_paso": "Lo que se hizo y lo que se obtuvo.",
#       "pregunto": True,
#       "causa": "documentacion",
#       "arreglo": "Lo que se cambia en el documento.",
#       "verificacion": ("docs/api.md", "Frase que debe aparecer"),
#       "estado": "resuelta",
#   },
OBSERVACIONES = []

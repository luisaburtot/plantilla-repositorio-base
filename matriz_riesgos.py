"""Matriz de riesgos del proyecto: servicio RAG (servicio_rag.py y sus piezas:
indexar_corpus.py, recuperacion.py, registro_rag.py) y enrutamiento de mensajes
de soporte (enrutamiento.py).

Cada fila: riesgo concreto, probabilidad 1-5, impacto 1-5 y una mitigación que
apunta a algo ya construido, con su número de bloque.
Los puntos de supervisión de los riesgos ALTO o CRITICO van como comentario
sobre cada fila: no son un campo del código.
Solo librería estándar. Ejecutar con: python matriz_riesgos.py
"""


def puntaje_riesgo(probabilidad, impacto):
    return probabilidad * impacto


def categoria_riesgo(puntaje):
    if puntaje >= 15:
        return "CRITICO"
    if puntaje >= 9:
        return "ALTO"
    if puntaje >= 4:
        return "MEDIO"
    return "BAJO"


mis_riesgos = [
    {"riesgo": "Clasificacion con formato inconsistente ('queja.') manda el mensaje a la ruta equivocada",
     "probabilidad": 2,  # muestra de 20 mensajes: 0 fuera de formato tras normalizar
     "impacto": 3,       # una queja respondida como pregunta, sin empatia
     "mitigacion": "Normalizacion .strip().lower() y ruta por defecto (Bloques 19-20); "
                   "dataset validado para PEFT (Bloque 29)"},
    {"riesgo": "Inyeccion de prompt via documento recuperado del vector store",
     "probabilidad": 2,  # el corpus son 5 documentos escritos por mi, sin texto de usuarios
     "impacto": 4,       # cambia la respuesta del modelo o expone las instrucciones
     "mitigacion": "filtrar_documentos_sospechosos en servicio_rag.py sobre el page_content "
                   "de cada Document, antes de armar el prompt (Bloque 31), y prompt v2 "
                   "anti-inyeccion registrado (Bloque 32)"},
    # Supervisión: antes de compartir logs/servicio_rag.jsonl, una persona corre
    # test_gate2.py (test_3) y revisa el archivo.
    {"riesgo": "Datos personales del usuario guardados en los logs con el mensaje completo",
     "probabilidad": 3,  # los mensajes de soporte suelen traer nombres o correos
     "impacto": 4,       # copia sin auditar de datos personales
     "mitigacion": "servicio_rag.py registra solo longitudes, conteos y huellas (Bloque 31); "
                   "test_3 de test_gate2.py lo comprueba"},
    # Supervisión: grafo_supervision.py, interrupt() antes de activar la versión;
    # servicio_rag.py solo usa la versión nueva si una persona la aprueba.
    {"riesgo": "Cambio del prompt del flujo RAG sin registro hace que las respuestas dejen de citar fuentes",
     "probabilidad": 3,  # el prompt se ajusta seguido
     "impacto": 3,       # respuestas sin citas ni aviso de contexto insuficiente
     "mitigacion": "RegistroDePrompts con huella y diff + punto de supervision (Bloque 32)"},
    # Supervisión: revisar git diff --cached antes de cada push.
    {"riesgo": "Clave GEMINI_API_KEY subida al repositorio dentro de .env o .env.example",
     "probabilidad": 2,  # .env esta en .gitignore, pero .env.example si se sube
     "impacto": 5,       # uso de la clave por terceros y cuota agotada
     "mitigacion": ".env fuera del repositorio y .env.example sin clave real"},
    {"riesgo": "Cuota diaria del plan gratuito agotada (429) deja mensajes sin respuesta",
     "probabilidad": 4,  # ocurrio con 20 peticiones por dia en gemini-3.8-flash
     "impacto": 2,       # el usuario recibe la respuesta generica, no un error
     "mitigacion": "procesar_mensaje_seguro y fallback respuesta_generica (Bloque 20)"},
    {"riesgo": "El fallback de la ruta de queja oculta una falla real y siempre responde generico",
     "probabilidad": 2,
     "impacto": 2,
     "mitigacion": "logger.error en procesar_mensaje_seguro (Bloque 20)"},
]

for r in mis_riesgos:
    r["puntaje"] = puntaje_riesgo(r["probabilidad"], r["impacto"])
    r["categoria"] = categoria_riesgo(r["puntaje"])

for r in sorted(mis_riesgos, key=lambda x: -x["puntaje"]):
    print(f"{r['categoria']:8} ({r['puntaje']:2}) - {r['riesgo']}")


def esta_en_el_limite(probabilidad, impacto):
    categoria_actual = categoria_riesgo(puntaje_riesgo(probabilidad, impacto))
    vecinos = [
        (probabilidad + 1, impacto), (probabilidad - 1, impacto),
        (probabilidad, impacto + 1), (probabilidad, impacto - 1),
    ]
    for p2, i2 in vecinos:
        if not (1 <= p2 <= 5 and 1 <= i2 <= 5):
            continue
        if categoria_riesgo(puntaje_riesgo(p2, i2)) != categoria_actual:
            return True
    return False


print()
for r in mis_riesgos:
    r["al_limite"] = esta_en_el_limite(r["probabilidad"], r["impacto"])
    if r["al_limite"]:
        print("revisar con otra persona:", r["riesgo"])

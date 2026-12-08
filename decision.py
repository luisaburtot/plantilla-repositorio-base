"""Método de decisión de personalización y esqueleto del documento.

Paso 1: recomendar_estrategia puntúa RAG, fine-tuning completo y PEFT según
cinco respuestas True/False con evidencia del proyecto.
Paso 2: generar_esqueleto_decision escribe decision_personalizacion.md con las
cuatro secciones; las marcas [COMPLETAR] se redactan a mano.

Uso: python decision.py
OJO: cada ejecución sobrescribe decision_personalizacion.md con el esqueleto.
"""


def recomendar_estrategia(respuestas):
    puntos = {"RAG": 0, "Fine-tuning completo": 0, "PEFT": 0}

    if respuestas["informacion_cambia_seguido"]:
        puntos["RAG"] += 3
    if respuestas["problema_de_formato_o_tono"]:
        puntos["PEFT"] += 2
        puntos["Fine-tuning completo"] += 1
    if respuestas["dataset_grande_y_de_calidad"]:
        puntos["Fine-tuning completo"] += 2
        puntos["PEFT"] += 1
    if respuestas["presupuesto_limitado_o_iterar_rapido"]:
        puntos["RAG"] += 2
        puntos["PEFT"] += 1
    if respuestas["necesita_multiples_variantes"]:
        puntos["PEFT"] += 2

    maximo = max(puntos.values())
    ganadoras = [tecnica for tecnica, p in puntos.items() if p == maximo]
    return puntos, ganadoras


# Caso: paso de clasificación de enrutamiento.py (pregunta, queja o sugerencia).
respuestas_mi_caso = {
    # Las 3 categorías son fijas; 0 fuentes cambiaron en los últimos 3 meses.
    "informacion_cambia_seguido": False,
    # 20 mensajes reales clasificados: 20 con la categoría correcta y 0 fuera de
    # formato después de .strip().lower(). Antes de normalizar, 19 de 20 venían
    # con mayúscula inicial ("Queja"); la normalización del código ya lo resuelve.
    "problema_de_formato_o_tono": False,
    # dataset_tuning.py tiene 12 ejemplos etiquetados: menos de 200.
    "dataset_grande_y_de_calidad": False,
    # Plan gratuito de Gemini: no puedo pagar más de 2 entrenamientos.
    "presupuesto_limitado_o_iterar_rapido": True,
    # Un solo clasificador para todo el sistema.
    "necesita_multiples_variantes": False,
}

if any(valor is None for valor in respuestas_mi_caso.values()):
    raise SystemExit("Completa las cinco respuestas con True o False antes de continuar.")

puntos, ganadoras = recomendar_estrategia(respuestas_mi_caso)
print(puntos)
print("candidatas:", ganadoras)


def generar_esqueleto_decision(problema, puntos, ganadoras):
    empate = len(ganadoras) > 1
    lineas = []
    lineas.append("# Decision de personalizacion")
    lineas.append("")
    lineas.append("## 1. El problema")
    lineas.append(problema)
    lineas.append("")
    lineas.append("## 2. Resultado del metodo de decision")
    for tecnica, p in sorted(puntos.items(), key=lambda x: -x[1]):
        lineas.append(f"- {tecnica}: {p} puntos")
    if empate:
        lineas.append("")
        lineas.append(f"**Empate entre: {', '.join(ganadoras)}**")
    lineas.append("")
    lineas.append("## 3. Tecnica elegida y por que")
    if empate:
        lineas.append(
            "[COMPLETAR: el puntaje no resolvio el empate solo -- "
            "justifica aqui con criterio propio]"
        )
    else:
        lineas.append(f"[COMPLETAR: por que {ganadoras[0]} responde mejor a este caso]")
    lineas.append("")
    lineas.append("## 4. Que necesitarias para ejecutarla")
    lineas.append(
        "[COMPLETAR: corpus faltante, o cantidad de ejemplos etiquetados que faltan]"
    )
    return "\n".join(lineas)


esqueleto = generar_esqueleto_decision(
    "El paso de clasificacion de enrutamiento.py debe responder siempre con una "
    "sola palabra exacta: pregunta, queja o sugerencia.",
    puntos,
    ganadoras,
)
print(esqueleto)

with open("decision_personalizacion.md", "w", encoding="utf-8") as f:
    f.write(esqueleto)

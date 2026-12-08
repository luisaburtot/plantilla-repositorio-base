"""Dataset validado para personalización con PEFT.

Ejemplos para la clasificación de mensajes de soporte de enrutamiento.py: la
salida debe ser siempre un JSON con la clave "categoria" y uno de tres valores
fijos (pregunta, queja o sugerencia).

Contenido:
  1. Dataset: 12 ejemplos variados, 4 por categoría.
  2. Balance entre categorías.
  3. Validación del formato, que debe devolver una lista vacía.
  4. esperar_a_que_termine(): solo se usa si se envía un tuning real.

Uso: python dataset_tuning.py
"""
import json
import time
from collections import Counter

from google import genai
from google.genai import types

# Clave del JSON que debe producir el modelo
CLAVES_ESPERADAS = ("categoria",)

# ---------------------------------------------------------------------------
# 1. Dataset: ejemplos que cubren las 3 categorías
# ---------------------------------------------------------------------------
# Cada par es (mensaje de soporte, salida EXACTA que el modelo debe aprender).
# Los mensajes son distintos en tema y redacción, no variaciones mínimas del
# mismo caso, para que el modelo generalice en vez de memorizar un patrón.
ejemplos_raw = [
    # --- pregunta ---
    ("¿Cómo cambio mi contraseña?",
     {"categoria": "pregunta"}),
    ("¿Puedo usar la misma cuenta en el celular y en el computador?",
     {"categoria": "pregunta"}),
    ("¿Dónde descargo la boleta de mi último pago?",
     {"categoria": "pregunta"}),
    ("Necesito saber si la app funciona sin conexión a internet.",
     {"categoria": "pregunta"}),
    # --- queja ---
    ("La app se cierra cada vez que subo una foto.",
     {"categoria": "queja"}),
    ("Me cobraron dos veces este mes y nadie me responde los correos.",
     {"categoria": "queja"}),
    ("Llevo tres días sin poder iniciar sesión, esto es inaceptable.",
     {"categoria": "queja"}),
    ("Las notificaciones me llegan con horas de atraso.",
     {"categoria": "queja"}),
    # --- sugerencia ---
    ("Estaría bueno que la app tuviera modo oscuro.",
     {"categoria": "sugerencia"}),
    ("Sería útil poder exportar el historial a una planilla.",
     {"categoria": "sugerencia"}),
    ("Podrían agregar un recordatorio antes de que venza la suscripción.",
     {"categoria": "sugerencia"}),
    ("Me gustaría poder elegir el idioma de la aplicación.",
     {"categoria": "sugerencia"}),
]


def construir_examples(ejemplos_raw: list[tuple[str, dict]]) -> list[types.TuningExample]:
    # json.dumps genera JSON válido (comillas dobles); ensure_ascii=False deja
    # las tildes legibles.
    return [
        types.TuningExample(text_input=texto, output=json.dumps(salida, ensure_ascii=False))
        for texto, salida in ejemplos_raw
    ]


examples = construir_examples(ejemplos_raw)


# ---------------------------------------------------------------------------
# 2. Balance entre categorías
# ---------------------------------------------------------------------------
# Si una categoría domina, el modelo entrenado tiende a clasificar todo como
# esa categoría por pura frecuencia, aunque cada ejemplo esté bien formado.
def chequear_balance(ejemplos_raw: list[tuple[str, dict]], clave: str) -> Counter:
    categorias = Counter(salida[clave] for _, salida in ejemplos_raw)
    return categorias


# ---------------------------------------------------------------------------
# 3. Validación antes de enviar nada
# ---------------------------------------------------------------------------
# Detecta: text_input vacío, output vacío, text_input duplicado, output que no
# es JSON válido y output al que le falta alguna clave esperada.
# No se detiene en el primer problema: los reporta todos.
def validar_dataset(
    examples: list[types.TuningExample], claves_esperadas: tuple[str, ...]
) -> list[str]:
    problemas = []
    vistos = set()
    for i, ej in enumerate(examples):
        if not ej.text_input or not ej.text_input.strip():
            problemas.append(f"ejemplo {i}: text_input vacio")
        if not ej.output or not ej.output.strip():
            problemas.append(f"ejemplo {i}: output vacio")
            continue
        if ej.text_input in vistos:
            problemas.append(f"ejemplo {i}: text_input duplicado")
        vistos.add(ej.text_input)
        try:
            salida = json.loads(ej.output)
        except json.JSONDecodeError:
            problemas.append(f"ejemplo {i}: output no es JSON valido")
            continue
        for clave in claves_esperadas:
            if clave not in salida:
                problemas.append(f'ejemplo {i}: output no tiene la clave "{clave}"')
    return problemas


# ---------------------------------------------------------------------------
# 4. Si se envía el trabajo, seguir su estado hasta que termine
# ---------------------------------------------------------------------------
# tune(...) devuelve un trabajo EN CURSO, no el modelo terminado. El estado se
# consulta con client.tunings.get. Llamar a tune otra vez crearía otro trabajo.
# Para detenerlo, usa client.tunings.cancel(name=...). Matar este script solo
# detiene la consulta; el trabajo sigue corriendo.
def esperar_a_que_termine(
    client: genai.Client, nombre_trabajo: str, intervalo_segundos: int = 30
) -> types.TuningJob:
    estados_finales = {
        types.JobState.JOB_STATE_SUCCEEDED,
        types.JobState.JOB_STATE_FAILED,
        types.JobState.JOB_STATE_CANCELLED,
        types.JobState.JOB_STATE_PARTIALLY_SUCCEEDED,
    }
    while True:
        trabajo = client.tunings.get(name=nombre_trabajo)
        print(f"estado actual: {trabajo.state}")
        if trabajo.state in estados_finales:
            return trabajo
        time.sleep(intervalo_segundos)


if __name__ == "__main__":
    # 1. Dataset
    print(len(examples), "ejemplos construidos")
    print(examples[0])

    # 2. Balance
    print()
    balance = chequear_balance(ejemplos_raw, "categoria")
    for categoria, cuenta in balance.most_common():
        print(f"{categoria}: {cuenta}")
    maximo = max(balance.values())
    minimo = min(balance.values())
    print(f"razon max/min: {maximo / minimo:.1f}x")

    # 3. Validación
    print()
    problemas = validar_dataset(examples, claves_esperadas=CLAVES_ESPERADAS)
    print(f"{len(examples)} ejemplos, {len(problemas)} problemas encontrados")
    for p in problemas:
        print(" -", p)

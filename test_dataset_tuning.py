"""Pruebas del dataset: cantidad, balance, validación y detección de errores.

No llaman a la API. Se ejecutan con: pytest test_dataset_tuning.py -v
"""
from google.genai import types

from dataset_tuning import (
    CLAVES_ESPERADAS,
    chequear_balance,
    ejemplos_raw,
    examples,
    validar_dataset,
)


def test_al_menos_10_ejemplos_y_mas_de_una_categoria():
    assert len(examples) >= 10
    assert len(chequear_balance(ejemplos_raw, "categoria")) > 1


# Ninguna categoría domina de forma extrema
def test_balance_sin_categoria_dominante():
    balance = chequear_balance(ejemplos_raw, "categoria")
    razon = max(balance.values()) / min(balance.values())
    # razón máxima/mínima aceptada entre categorías: 3.0x
    assert razon <= 3.0


# La validación devuelve una lista vacía
def test_validacion_devuelve_lista_vacia():
    assert validar_dataset(examples, claves_esperadas=CLAVES_ESPERADAS) == []


# Un ejemplo roto a propósito ES detectado
def test_validador_detecta_ejemplos_rotos():
    rotos = examples + [
        # output sin la clave esperada
        types.TuningExample(text_input="Mensaje nuevo sin clave", output='{"tipo": "queja"}'),
        # text_input duplicado y output que no es JSON
        types.TuningExample(text_input=ejemplos_raw[0][0], output="no es json"),
        # JSON con comillas simples: se ve bien a simple vista, pero no es JSON válido
        types.TuningExample(text_input="Otro mensaje", output="{'categoria': 'queja'}"),
    ]
    problemas = validar_dataset(rotos, claves_esperadas=CLAVES_ESPERADAS)
    assert 'ejemplo 12: output no tiene la clave "categoria"' in problemas
    assert "ejemplo 13: text_input duplicado" in problemas
    assert "ejemplo 13: output no es JSON valido" in problemas
    assert "ejemplo 14: output no es JSON valido" in problemas
    assert len(problemas) == 4

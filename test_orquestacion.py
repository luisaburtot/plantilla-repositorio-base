"""Pruebas del manejo de errores por paso (Bloque 20), sin llamar a la API real.

Comando (desde la carpeta del proyecto):
    pytest test_orquestacion.py
"""

from unittest.mock import MagicMock

from langchain_core.runnables import RunnableLambda

from enrutamiento import (
    construir_cadena_con_enrutamiento,
    construir_cadena_queja_segura,
    procesar_mensaje_seguro,
)


def test_cadena_queja_usa_fallback_ante_fallo_del_modelo():
    # Un RunnableLambda real que siempre falla, en lugar de cadena_queja.
    def fallar_a_proposito(x):
        raise ConnectionError("simulado")
    cadena_queja_falsa = RunnableLambda(fallar_a_proposito)
    cadena_queja_segura = construir_cadena_queja_segura(
        cadena_queja_falsa
    )

    resultado = cadena_queja_segura.invoke(
        {"mensaje": "esto no funciona"}
    )

    assert "equipo" in resultado.lower()


def test_procesar_mensaje_seguro_no_propaga_excepciones():
    # Falla la clasificación, antes de elegir ruta: solo el try/except de
    # procesar_mensaje_seguro lo cubre.
    clasificacion_falsa = MagicMock()
    clasificacion_falsa.side_effect = ConnectionError(
        "simulado"
    )

    cadena_falsa = construir_cadena_con_enrutamiento(
        paso_clasificacion=clasificacion_falsa,
    )

    resultado = procesar_mensaje_seguro(
        cadena_falsa, "mensaje de prueba"
    )

    assert "no pudimos procesar" in resultado.lower()

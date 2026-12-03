"""Prueba de la chain de tres pasos (Bloque 18), sin llamar a la API real.

Comando (desde la carpeta del proyecto):
    pytest test_cadena_tres_pasos.py
"""

from unittest.mock import MagicMock

from langchain_core.messages import AIMessage

from cadena_tres_pasos import construir_cadena


def test_cadena_conecta_los_tres_pasos():
    # side_effect con una lista: el mock devuelve un valor distinto en cada
    # llamada, en orden (traducción, resumen, formato). Va en el mock mismo, no
    # en .invoke, y cada valor es un AIMessage real porque StrOutputParser
    # necesita leer su .content.
    modelo_falso = MagicMock()
    modelo_falso.side_effect = [
        AIMessage(content="punto 1\npunto 2\npunto 3"),
        AIMessage(content="texto simplificado"),
        AIMessage(content="- viñeta 1\n- viñeta 2"),
    ]
    cadena = construir_cadena(modelo_falso)
    resultado = cadena.invoke({"texto": "texto de prueba"})
    assert modelo_falso.call_count == 3
    assert "viñeta" in resultado

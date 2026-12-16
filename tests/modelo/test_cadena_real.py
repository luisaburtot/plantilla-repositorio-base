"""Pruebas de la cadena con el modelo real.

Consultan a Gemini con la clave del archivo .env, así que necesitan
conexión a internet. Sin clave se saltan y pytest lo informa. Hacen tres
consultas en total.
"""
import pytest
from dotenv import load_dotenv

from servicio import cadena, config, logica

# Carga las variables del archivo .env, entre ellas la clave.
load_dotenv()

pytestmark = pytest.mark.skipif(
    not config.modelo_configurado(),
    reason="necesita GEMINI_API_KEY en el archivo .env",
)


class ModeloEspia:
    """Consulta a Gemini y guarda cada prompt que recibe."""

    def __init__(self):
        self.prompts = []
        self.modelo = cadena.ModeloGemini()

    def generar(self, prompt):
        self.prompts.append(prompt)
        return self.modelo.generar(prompt)


def test_gemini_responde_un_texto():
    alerta = logica.buscar_alerta("A-001")
    prompt = cadena.construir_prompt(alerta, cadena.recuperar(alerta))
    texto = cadena.ModeloGemini().generar(prompt)
    assert isinstance(texto, str)
    assert texto.strip()


def test_la_cadena_completa_cita_el_procedimiento_que_recibio():
    espia = ModeloEspia()
    analisis = cadena.ejecutar(logica.buscar_alerta("A-001"), modelo=espia)
    # El prompt que recibió Gemini traía el procedimiento de la firma.
    assert "Archivo: P-01.md" in espia.prompts[0]
    assert analisis["accion"] == "bloquear"
    assert analisis["fuentes"] == ["P-01.md"]
    assert analisis["gravedad"] in cadena.GRAVEDADES
    assert analisis["resumen"].strip()


def test_una_firma_sin_procedimiento_se_escala_sin_fuentes():
    analisis = cadena.ejecutar(logica.buscar_alerta("A-009"))
    assert analisis["accion"] == "escalar"
    assert analisis["fuentes"] == []

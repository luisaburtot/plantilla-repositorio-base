"""Ejecuta la cadena paso a paso y muestra la forma de cada resultado.

Uso: python diagnostico.py [ID_DE_ALERTA]
Sin identificador usa la alerta A-001. Se ejecuta desde la raíz del
repositorio, sin Docker. El paso generar consulta a Gemini con la clave del
archivo .env: hace una consulta. Si un paso falla, se detiene y dice cuál.
"""
import sys

from dotenv import load_dotenv

from servicio import cadena, logica

# Carga las variables del archivo .env, entre ellas la clave.
load_dotenv()


def forma(valor):
    """Resume un valor: de una lista o un diccionario, sus claves."""
    if isinstance(valor, list):
        claves = sorted(
            {k for e in valor if isinstance(e, dict) for k in e}
        )
        return f"lista de {len(valor)} elemento(s), claves {claves}"
    if isinstance(valor, dict):
        return f"diccionario con las claves {sorted(valor)}"
    return f"{type(valor).__name__}: {str(valor)[:45]!r}"


def paso(nombre, funcion, *args):
    """Ejecuta un componente e imprime la forma de lo que devuelve."""
    try:
        resultado = funcion(*args)
    except Exception as error:
        print(f"FALLA {nombre} -> {type(error).__name__}: {error}")
        raise SystemExit(1)
    print(f"ok    {nombre} -> {forma(resultado)}")
    return resultado


def main(alerta_id):
    alerta = logica.buscar_alerta(alerta_id)
    if alerta is None:
        print(f"No existe la alerta {alerta_id}")
        raise SystemExit(2)
    modelo = cadena.ModeloGemini()
    fragmentos = paso("recuperar", cadena.recuperar, alerta)
    prompt = paso(
        "construir_prompt",
        cadena.construir_prompt,
        alerta,
        fragmentos,
    )
    texto = paso("generar", modelo.generar, prompt)
    analisis = paso("empaquetar", cadena.empaquetar, texto, fragmentos)
    paso(
        "asegurar",
        cadena.asegurar,
        analisis,
        fragmentos,
        cadena.apoyo_de(alerta, fragmentos),
    )


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]) or "A-001")

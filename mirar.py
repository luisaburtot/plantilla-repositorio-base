"""Muestra la respuesta del servicio a una o varias peticiones.

Uso:
    python mirar.py GET /alertas
    python mirar.py POST /alertas/A-001/decision '{"decision": "aprobar"}'
    python mirar.py POST /alertas/A-001/analisis GET /alertas/A-001/decision
Cada peticion empieza con su metodo. Todas van, en orden, a la misma
aplicacion en memoria: asi una deja preparado lo que necesita la
siguiente. El cuerpo es JSON; la ruta y el cuerpo admiten escapes como
\\uff10. Una peticion de analisis consulta a Gemini con la clave del
archivo .env.
"""

import json
import os
import sys
import tempfile

from dotenv import load_dotenv
from fastapi.testclient import TestClient

from servicio.main import app

# Las variables del archivo .env, entre ellas la clave, y un archivo
# temporal para las decisiones que se tomen.
load_dotenv()
os.environ["RUTA_DECISIONES"] = os.path.join(
    tempfile.mkdtemp(), "decisiones.jsonl"
)

METODOS = ("GET", "POST", "PUT", "DELETE")


def separar(argumentos):
    """Agrupa los argumentos en peticiones: metodo, ruta y cuerpo."""
    peticiones = []
    for argumento in argumentos:
        if argumento.upper() in METODOS:
            peticiones.append([argumento.upper()])
        elif peticiones:
            peticiones[-1].append(argumento)
    return peticiones


def main(argumentos):
    peticiones = separar(argumentos)
    if not peticiones or any(len(p) < 2 for p in peticiones):
        print(__doc__)
        return 2
    cliente = TestClient(app, raise_server_exceptions=False)
    for metodo, ruta, *resto in peticiones:
        # La ruta se lee como un texto JSON, para que acepte los escapes.
        ruta = json.loads(f'"{ruta}"')
        cuerpo = json.loads(resto[0]) if resto else None
        r = cliente.request(metodo, ruta, json=cuerpo)
        # Con varias peticiones, cada respuesta lleva delante la suya.
        if len(peticiones) > 1:
            print(f"{metodo} {ruta}")
        print(f"estado {r.status_code}")
        print(json.dumps(r.json(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

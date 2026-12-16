"""Interfaz web mínima del analista de alertas.

Muestra una página con un campo para escribir el identificador de una
alerta. La página pide el análisis a esta misma aplicación, y esta se lo
pide a la API por la dirección que indica la variable de entorno API_URL.
Lo que la API contesta se devuelve tal cual, también sus errores.
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

# Dirección de la API. En la composición es el nombre de su servicio.
API_URL = os.environ.get("API_URL", "http://api:8000")
app = FastAPI(title="Interfaz del analista de alertas")

# La página: un campo, un botón y el lugar donde se muestra la respuesta.
PAGINA = """<!doctype html>
<meta charset="utf-8">
<title>Analista de alertas</title>
<h1>Analista de alertas</h1>
<input id="q" size="40" placeholder="Identificador de la alerta: A-001">
<button onclick="analizar()">Analizar</button>
<pre id="r"></pre>
<script>
async function analizar() {
  const q = encodeURIComponent(document.getElementById("q").value);
  const r = await fetch("/analizar?alerta_id=" + q);
  document.getElementById("r").textContent =
    JSON.stringify(await r.json(), null, 2);
}
</script>"""


@app.get("/", response_class=HTMLResponse)
def inicio():
    """Devuelve la página."""
    return PAGINA


@app.get("/salud")
def salud():
    """Dice que la interfaz responde y a qué dirección llama."""
    return {"estado": "ok", "api": API_URL}


@app.get("/analizar")
def analizar(alerta_id: str):
    """Pide a la API el análisis de una alerta y devuelve su respuesta."""
    # El identificador va dentro de la ruta: se codifica para que ningún
    # carácter suyo cambie la dirección a la que se llama.
    ruta = "/alertas/" + urllib.parse.quote(alerta_id, safe="") + "/analisis"
    peticion = urllib.request.Request(API_URL + ruta, method="POST")
    try:
        with urllib.request.urlopen(peticion, timeout=5) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        # La API respondió con un error: se entrega con su mismo estado.
        return JSONResponse(json.loads(e.read()), status_code=e.code)
    except OSError:
        # No hubo respuesta: la API está apagada o la dirección es otra.
        return JSONResponse(
            {
                "codigo": "api_no_disponible",
                "mensaje": "No se pudo contactar a la API.",
            },
            status_code=502,
        )

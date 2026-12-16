"""Interfaz web del analista de alertas.

Muestra una página con la lista de alertas, que se actualiza sola. Desde la
página se pide el análisis de una alerta y se aprueba o se rechaza su
bloqueo. La página habla con esta misma aplicación, y esta le pide cada
cosa a la API por la dirección que indica la variable de entorno API_URL.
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

# Segundos que se espera a la API. Un análisis incluye la consulta a Gemini.
ESPERA = 60

app = FastAPI(title="Interfaz del analista de alertas")

# La página: el estado del servicio, la tabla de alertas y el código que la
# mantiene al día. Los textos se escriben con textContent, que no interpreta
# etiquetas.
PAGINA = """<!doctype html>
<html lang="es">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Analista de alertas</title>
<style>
  body { font-family: system-ui, sans-serif; margin: 24px auto; max-width: 1180px;
         padding: 0 16px; color: #1c2430; background: #f6f7f9; }
  h1 { font-size: 22px; margin: 0 0 4px; }
  p { margin: 0 0 14px; color: #4a5563; }
  #estado span { display: inline-block; margin-right: 8px; padding: 2px 10px;
         border-radius: 10px; background: #e3e7ee; font-size: 13px; }
  table { border-collapse: collapse; width: 100%; background: #fff; }
  th, td { border: 1px solid #d5dae2; padding: 8px 10px; font-size: 14px;
         text-align: left; vertical-align: top; }
  th { background: #eef1f5; }
  .marca { display: inline-block; padding: 1px 8px; border-radius: 9px;
         font-size: 12px; font-weight: 600; margin-right: 6px; }
  .alta, .aprobado { background: #f9d6d2; color: #8a1c13; }
  .accion { background: #dce6f7; color: #1d3a6b; }
  .media, .pendiente { background: #fdebc8; color: #7a4b00; }
  .baja, .rechazado, .cumplido { background: #e3e7ee; color: #3b4554; }
  .nota { color: #5b6675; font-size: 13px; }
  button { font: inherit; font-size: 13px; padding: 3px 10px; margin: 2px 4px 2px 0;
         cursor: pointer; }
  #aviso { color: #8a1c13; min-height: 20px; margin: 8px 0; font-size: 14px; }
</style>
<h1>Analista de alertas</h1>
<p>Alertas del detector de intrusos. El agente analiza cada una con Gemini y
el procedimiento de su firma, y propone si se bloquea la dirección de origen.</p>
<div id="estado"></div>
<div id="aviso"></div>
<table>
  <thead><tr><th>Alerta</th><th>Firma</th><th>Origen y destino</th>
  <th>Análisis del agente</th><th>Bloqueo</th></tr></thead>
  <tbody id="filas"></tbody>
</table>
<p class="nota" id="pie"></p>
<input id="q" size="28" placeholder="Identificador de la alerta: A-001">
<button onclick="analizar(document.getElementById('q').value)">Analizar</button>
<pre id="r"></pre>
<script>
// Alertas cuyo análisis está en curso.
const enCurso = new Set();

// Crea un elemento con su clase y su texto.
function crear(etiqueta, texto, clase) {
  const e = document.createElement(etiqueta);
  if (texto !== undefined) e.textContent = texto;
  if (clase) e.className = clase;
  return e;
}

// Crea un botón que llama a una función al pulsarlo.
function boton(texto, accion) {
  const b = crear("button", texto);
  b.onclick = accion;
  return b;
}

// Muestra un mensaje de error, o lo borra si no se da ninguno.
function avisar(texto) {
  document.getElementById("aviso").textContent = texto || "";
}

// Devuelve la hora local de una alerta. Suricata escribe la fecha como
// 2026-12-16T03:45:02.387958+0000: se toma hasta los segundos y se le pone
// el desfase horario con dos puntos, que es como lo entiende el navegador.
function horaLocal(fecha) {
  const iso = fecha.slice(0, 19) + fecha.slice(-5, -2) + ":" + fecha.slice(-2);
  const momento = new Date(iso);
  if (isNaN(momento)) return fecha.slice(11, 19);
  return momento.toLocaleTimeString([], {hour12: false});
}

// Pide el análisis de una alerta y vuelve a dibujar la tabla.
async function analizar(id) {
  enCurso.add(id);
  actualizar();
  const r = await fetch("/analizar?alerta_id=" + encodeURIComponent(id));
  const datos = await r.json();
  enCurso.delete(id);
  document.getElementById("r").textContent = JSON.stringify(datos, null, 2);
  avisar(r.ok ? "" : datos.mensaje);
  actualizar();
}

// Envía la decisión de la persona sobre el bloqueo de una alerta.
async function decidir(id, decision) {
  const r = await fetch("/decidir?alerta_id=" + encodeURIComponent(id) +
                        "&decision=" + decision, {method: "POST"});
  const datos = await r.json();
  avisar(r.ok ? "" : datos.mensaje);
  actualizar();
}

// Dibuja la celda del análisis de una alerta.
function celdaAnalisis(alerta) {
  const td = crear("td");
  if (enCurso.has(alerta.id)) {
    td.append(crear("span", "El agente está analizando…", "nota"));
  } else if (alerta.analisis) {
    const a = alerta.analisis;
    td.append(crear("span", "gravedad " + a.gravedad, "marca " + a.gravedad));
    td.append(crear("span", a.accion, "marca accion"));
    td.append(crear("div", a.resumen));
    const fuentes = a.fuentes.length ? a.fuentes.join(", ") : "ninguna";
    td.append(crear("div", "Fuentes: " + fuentes, "nota"));
  } else {
    td.append(boton("Analizar", () => analizar(alerta.id)));
  }
  return td;
}

// Dibuja la celda del bloqueo de una alerta.
function celdaBloqueo(alerta) {
  const td = crear("td");
  const b = alerta.bloqueo;
  if (!b) {
    td.append(crear("span", alerta.analisis ? "Sin bloqueo" : "", "nota"));
    return td;
  }
  if (b.estado === "pendiente") {
    td.append(crear("span", "pendiente", "marca pendiente"));
    td.append(crear("div", "Espera la decisión de una persona.", "nota"));
    td.append(boton("Aprobar", () => decidir(alerta.id, "aprobar")));
    td.append(boton("Rechazar", () => decidir(alerta.id, "rechazar")));
    return td;
  }
  // Segundos que le quedan a un bloqueo aprobado.
  const fin = new Date(b.fecha).getTime() + b.vence_en * 1000;
  const quedan = Math.ceil((fin - Date.now()) / 1000);
  if (b.estado === "aprobado" && quedan > 0) {
    td.append(crear("span", "aprobado", "marca aprobado"));
    td.append(crear("div", "Bloqueo de " + b.direccion + ": quedan " + quedan + " s"));
  } else if (b.estado === "aprobado") {
    td.append(crear("span", "plazo cumplido", "marca cumplido"));
    td.append(crear("div", "El bloqueo de " + b.direccion + " ya venció.", "nota"));
  } else {
    td.append(crear("span", "rechazado", "marca rechazado"));
  }
  td.append(crear("div", "Decidió: " + b.decidido_por + ", en modo " + b.modo, "nota"));
  return td;
}

// Pide a la API su estado y sus alertas y dibuja la página.
async function actualizar() {
  const estado = document.getElementById("estado");
  const filas = document.getElementById("filas");
  try {
    const salud = await (await fetch("/estado")).json();
    estado.replaceChildren(
      crear("span", "Modo: " + (salud.modo || "sin dato")),
      crear("span", "Modelo: " + (salud.modelo || "sin dato")));
    const r = await fetch("/alertas");
    const alertas = await r.json();
    if (!r.ok) { avisar(alertas.mensaje); return; }
    // Las más recientes arriba, hasta treinta.
    const visibles = alertas.slice(-30).reverse();
    filas.replaceChildren();
    for (const alerta of visibles) {
      const tr = crear("tr");
      const id = crear("td");
      id.append(crear("strong", alerta.id));
      id.append(crear("div", horaLocal(alerta.fecha), "nota"));
      const firma = crear("td");
      firma.append(crear("div", alerta.nombre));
      firma.append(crear("div", "Firma " + alerta.firma + ", severidad " +
                         alerta.severidad + ", ruta " + alerta.ruta, "nota"));
      tr.append(id, firma, crear("td", alerta.origen + " → " + alerta.destino),
                celdaAnalisis(alerta), celdaBloqueo(alerta));
      filas.append(tr);
    }
    document.getElementById("pie").textContent = alertas.length === 0
      ? "Todavía no hay alertas."
      : "Alertas recibidas: " + alertas.length + ". Se muestran las " +
        visibles.length + " más recientes.";
  } catch (error) {
    avisar("No se pudo actualizar la página.");
  }
}

actualizar();
setInterval(actualizar, 2000);
</script>
</html>"""


def pedir(metodo, ruta, cuerpo=None):
    """Hace una petición a la API y devuelve lo que contesta."""
    datos = None
    cabeceras = {}
    if cuerpo is not None:
        datos = json.dumps(cuerpo).encode("utf-8")
        cabeceras["Content-Type"] = "application/json"
    peticion = urllib.request.Request(
        API_URL + ruta, data=datos, headers=cabeceras, method=metodo
    )
    try:
        with urllib.request.urlopen(peticion, timeout=ESPERA) as r:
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


def ruta_de(alerta_id, final):
    """Arma la ruta de la API para una alerta.

    El identificador va dentro de la ruta: se codifica para que ningún
    carácter suyo cambie la dirección a la que se llama.
    """
    return "/alertas/" + urllib.parse.quote(alerta_id, safe="") + final


@app.get("/", response_class=HTMLResponse)
def inicio():
    """Devuelve la página."""
    return PAGINA


@app.get("/salud")
def salud():
    """Dice que la interfaz responde y a qué dirección llama."""
    return {"estado": "ok", "api": API_URL}


@app.get("/estado")
def estado():
    """Pide a la API su estado: el modo de decisión y si tiene clave."""
    return pedir("GET", "/salud")


@app.get("/alertas")
def alertas():
    """Pide a la API la lista de alertas, con su análisis y su bloqueo."""
    return pedir("GET", "/alertas")


@app.get("/analizar")
def analizar(alerta_id: str):
    """Pide a la API el análisis de una alerta y devuelve su respuesta."""
    return pedir("POST", ruta_de(alerta_id, "/analisis"))


@app.post("/decidir")
def decidir(alerta_id: str, decision: str):
    """Envía a la API la decisión de una persona sobre un bloqueo."""
    return pedir(
        "POST", ruta_de(alerta_id, "/decision"), {"decision": decision}
    )

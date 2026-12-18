"""Interfaz web del analista de alertas.

Muestra una página que se actualiza sola, con cuatro partes: quién decide
los bloqueos, los bloqueos que esperan una decisión, el registro de
respuestas y la lista de alertas. Desde la página se cambia el modo de
decisión, se aprueba o se rechaza un bloqueo y se pide el análisis o la
explicación de una alerta. La página habla con esta misma aplicación, y
esta le pide cada cosa a la API por la dirección que indica la variable de
entorno API_URL. Lo que la API contesta se devuelve tal cual, también sus
errores.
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
  h2 { font-size: 17px; margin: 0 0 10px; }
  p { margin: 0 0 14px; color: #4a5563; }
  #estado span { display: inline-block; margin: 0 8px 8px 0; padding: 2px 10px;
         border-radius: 10px; background: #e3e7ee; font-size: 13px; }
  .caja { background: #fff; border: 1px solid #d5dae2; padding: 16px; margin: 0 0 22px; }
  .opciones { display: grid; gap: 12px; margin: 0 0 12px;
         grid-template-columns: repeat(auto-fit, minmax(min(340px, 100%), 1fr)); }
  .opcion { font: inherit; text-align: left; border: 1px solid #8792a2; background: #fff;
         color: #1c2430; padding: 13px 15px; margin: 0; cursor: pointer;
         display: flex; flex-direction: column; justify-content: flex-start; gap: 4px; }
  .opcion.activa { border: 2px solid #1d3a6b; background: #dce6f7; padding: 12px 14px;
         cursor: default; }
  .opcion strong { font-size: 16px; margin-right: 8px; }
  .opcion div { font-size: 14px; }
  .opcion .cambio { color: #1d3a6b; font-weight: 600; text-decoration: underline; }
  .activo { background: #1d3a6b; color: #fff; }
  .dos { display: flex; flex-wrap: wrap; gap: 22px; align-items: flex-start; margin: 0 0 22px; }
  .dos section:first-child { flex: 999 1 520px; min-width: 0; }
  .dos section:last-child { flex: 1 1 400px; min-width: 0; }
  .espera { background: #fff; border: 1px solid #d5dae2; padding: 14px 16px; margin: 0 0 10px; }
  .espera div { margin-top: 8px; }
  .espera strong { font-size: 16px; margin-right: 10px; }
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
  button.principal, button.secundario { font-size: 14px; font-weight: 600; min-height: 44px;
         padding: 0 18px; margin: 0 8px 0 0; }
  button.principal { border: 1px solid #1d3a6b; background: #1d3a6b; color: #fff; }
  button.secundario { border: 1px solid #8792a2; background: #fff; color: #1c2430; }
  #aviso { color: #8a1c13; min-height: 20px; margin: 8px 0; font-size: 14px; }
  pre { white-space: pre-wrap; }
</style>
<h1>Analista de alertas</h1>
<p>Alertas del detector de intrusos. El agente analiza cada una con Gemini y
el procedimiento de su firma, y propone si se bloquea la dirección de origen.</p>
<div id="estado"></div>
<div id="aviso"></div>
<div class="caja">
  <h2>¿Quién decide los bloqueos?</h2>
  <div class="opciones" id="opciones"></div>
  <div class="nota" id="nota-modo"></div>
</div>
<div class="dos">
  <section>
    <h2 id="titulo-esperan">Esperan tu decisión</h2>
    <div id="esperan"></div>
  </section>
  <section>
    <h2>Respuestas</h2>
    <table>
      <thead><tr><th>Hora</th><th>Qué se decidió</th><th>Quién</th></tr></thead>
      <tbody id="respuestas"></tbody>
    </table>
    <p class="nota" id="pie-respuestas"></p>
  </section>
</div>
<h2>Alertas</h2>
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
// Alertas cuyo análisis está en curso y alertas cuya explicación está en curso.
const enCurso = new Set();
const explicando = new Set();

// Nombre de cada modo como se muestra en la página.
const NOMBRES = {automatico: "automático", supervisado: "supervisado"};

// Crea un elemento con su clase y su texto.
function crear(etiqueta, texto, clase) {
  const e = document.createElement(etiqueta);
  if (texto !== undefined) e.textContent = texto;
  if (clase) e.className = clase;
  return e;
}

// Crea un botón que llama a una función al pulsarlo.
function boton(texto, accion, clase) {
  const b = crear("button", texto, clase);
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

// Devuelve la hora local de un momento, dado en milisegundos.
function horaDe(milisegundos) {
  return new Date(milisegundos).toLocaleTimeString([], {hour12: false});
}

// Pide el análisis de una alerta y vuelve a dibujar la página.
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

// Pide la explicación de una alerta y vuelve a dibujar la página.
async function explicar(id) {
  explicando.add(id);
  actualizar();
  const r = await fetch("/explicar?alerta_id=" + encodeURIComponent(id));
  const datos = await r.json();
  explicando.delete(id);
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

// Cambia el modo de decisión. Antes de dejar al agente decidir solo, pide
// una confirmación.
async function cambiarModo(modo) {
  if (modo === "automatico" && !confirm(
      "¿Dejar que el agente decida? Aplicará por su cuenta los bloqueos " +
      "que el procedimiento autoriza, también los que ya esperan tu " +
      "decisión.")) return;
  const r = await fetch("/modo?modo=" + modo, {method: "POST"});
  const datos = await r.json();
  avisar(r.ok ? "" : datos.mensaje);
  actualizar();
}

// Dibuja una de las dos opciones de modo. La vigente no se puede pulsar.
function opcionDeModo(modo, vigente, titulo, detalle, cambio) {
  const b = crear("button", undefined, "opcion");
  const cabeza = crear("div");
  cabeza.append(crear("strong", titulo));
  b.append(cabeza);
  if (modo === vigente) {
    b.className = "opcion activa";
    b.disabled = true;
    cabeza.append(crear("span", "Activo", "marca activo"));
    b.append(crear("div", detalle));
  } else {
    b.append(crear("div", detalle));
    b.append(crear("div", cambio, "cambio"));
    b.onclick = () => cambiarModo(modo);
  }
  return b;
}

// Dibuja las dos opciones de modo y la nota que dice desde cuándo rige.
function dibujarModo(modo) {
  document.getElementById("opciones").replaceChildren(
    opcionDeModo("automatico", modo.modo, "El agente (automático)",
      "Aplica por su cuenta los bloqueos que el procedimiento autoriza, " +
      "también los que ya esperaban. Los demás esperan a una persona.",
      "Dejar que decida el agente"),
    opcionDeModo("supervisado", modo.modo, "Una persona (supervisado)",
      "El agente analiza y propone. Ningún bloqueo se aplica hasta que " +
      "alguien lo apruebe.", "Desactivar el agente y decidir yo"));
  let desde = "Es el modo con que arrancó el servicio.";
  if (modo.decidido_por === "persona") {
    desde = "En " + NOMBRES[modo.modo] + " desde las " +
            horaDe(new Date(modo.fecha).getTime()) + "; lo cambió una persona.";
  }
  document.getElementById("nota-modo").textContent = desde +
    " Al pasar a automático, el agente aplica también los bloqueos " +
    "pendientes que su procedimiento autoriza; los demás siguen esperando " +
    "a una persona.";
}

// Devuelve las marcas de gravedad y de acción de un análisis.
function marcas(analisis) {
  const d = crear("div");
  d.append(crear("span", "gravedad " + analisis.gravedad, "marca " + analisis.gravedad));
  d.append(crear("span", analisis.accion, "marca accion"));
  return d;
}

// Devuelve el texto de las fuentes de un análisis.
function fuentesDe(analisis) {
  return analisis.fuentes.length ? analisis.fuentes.join(", ") : "ninguna";
}

// Dibuja la explicación de una alerta, o el botón para pedirla si hay
// documentación descargada. Sin nada que mostrar devuelve null.
function bloqueExplicacion(alerta, doc) {
  if (explicando.has(alerta.id)) {
    return crear("div", "El agente está leyendo la documentación…", "nota");
  }
  const e = alerta.explicacion;
  if (e) {
    const d = crear("div");
    d.append(crear("div", "Cómo se detectó: " + e.explicacion));
    if (e.documentacion.length) {
      d.append(crear("div", "Documentación de Suricata (" + e.version + "): " +
                     e.documentacion.join(", "), "nota"));
    } else if (doc.version) {
      // Una explicación que no se mostró se puede pedir otra vez.
      d.append(boton("Pedir la explicación otra vez", () => explicar(alerta.id)));
    }
    return d;
  }
  if (alerta.analisis && doc.version) {
    const d = crear("div");
    d.append(boton("Explicar con la documentación", () => explicar(alerta.id)));
    return d;
  }
  return null;
}

// Dibuja un bloqueo que espera la decisión de una persona, con sus dos
// opciones. modo es el modo de decisión vigente.
function cajaDeEspera(alerta, doc, modo) {
  const a = alerta.analisis, b = alerta.bloqueo;
  const caja = crear("div", undefined, "espera");
  caja.append(crear("strong", alerta.id));
  caja.append(crear("span", alerta.nombre));
  caja.append(crear("span", "  " + horaLocal(alerta.fecha) + " · " + alerta.origen +
                    " → " + alerta.destino, "nota"));
  const m = marcas(a);
  m.append(crear("span", "pendiente", "marca pendiente"));
  caja.append(m);
  caja.append(crear("div", a.resumen));
  // En automático solo queda pendiente lo que el procedimiento reserva
  // para una persona.
  const motivo = modo === "automatico"
    ? "su procedimiento no autoriza el bloqueo automático."
    : "el modo es supervisado.";
  caja.append(crear("div", "Fuentes: " + fuentesDe(a) +
                    ". Espera a una persona porque " + motivo, "nota"));
  const explicacion = bloqueExplicacion(alerta, doc);
  if (explicacion) caja.append(explicacion);
  const botones = crear("div");
  botones.append(boton("Aprobar bloqueo de " + b.vence_en + " s",
                       () => decidir(alerta.id, "aprobar"), "principal"));
  botones.append(boton("Rechazar", () => decidir(alerta.id, "rechazar"), "secundario"));
  caja.append(botones);
  return caja;
}

// Dibuja los bloqueos que esperan una decisión.
function dibujarEsperan(alertas, doc, modo) {
  const pendientes = alertas.filter(
    (a) => a.bloqueo && a.bloqueo.estado === "pendiente").reverse();
  document.getElementById("titulo-esperan").textContent =
    "Esperan tu decisión: " + pendientes.length;
  const lugar = document.getElementById("esperan");
  lugar.replaceChildren();
  for (const alerta of pendientes) lugar.append(cajaDeEspera(alerta, doc, modo));
  if (pendientes.length === 0) {
    lugar.append(crear("p", "No hay bloqueos pendientes.", "nota"));
  }
}

// Dibuja el registro de respuestas: bloqueos decididos y cambios de modo.
function dibujarRespuestas(respuestas) {
  const filas = document.getElementById("respuestas");
  filas.replaceChildren();
  for (const r of respuestas) {
    const tr = crear("tr");
    const momento = new Date(r.fecha).getTime();
    const que = crear("td");
    if (r.tipo === "modo") {
      que.append(crear("div", "Modo cambiado a " + NOMBRES[r.modo]));
      que.append(crear("div", "antes: " + NOMBRES[r.anterior], "nota"));
    } else if (r.estado === "aprobado") {
      const fin = momento + r.vence_en * 1000;
      que.append(crear("div", r.alerta_id + " · bloqueo aprobado"));
      que.append(crear("div", r.direccion + " por " + r.vence_en + " s; " +
                       (fin > Date.now() ? "vence" : "venció") + " a las " +
                       horaDe(fin), "nota"));
    } else {
      que.append(crear("div", r.alerta_id + " · bloqueo rechazado"));
      que.append(crear("div", r.direccion + " no se bloqueó", "nota"));
    }
    tr.append(crear("td", horaDe(momento)), que, crear("td", r.decidido_por));
    filas.append(tr);
  }
  document.getElementById("pie-respuestas").textContent = respuestas.length === 0
    ? "Todavía no hay respuestas."
    : "Cada respuesta queda guardada con su hora y con quién la dio.";
}

// Dibuja la celda del análisis de una alerta.
function celdaAnalisis(alerta, doc) {
  const td = crear("td");
  if (enCurso.has(alerta.id)) {
    td.append(crear("span", "El agente está analizando…", "nota"));
  } else if (alerta.analisis) {
    const a = alerta.analisis;
    td.append(marcas(a));
    if (alerta.bloqueo && alerta.bloqueo.estado === "pendiente") {
      // El resumen y la explicación de un bloqueo pendiente van arriba.
      td.append(crear("div", "Fuentes: " + fuentesDe(a) +
                      ". El resumen está arriba, en «Esperan tu decisión».", "nota"));
    } else {
      td.append(crear("div", a.resumen));
      td.append(crear("div", "Fuentes: " + fuentesDe(a), "nota"));
      const explicacion = bloqueExplicacion(alerta, doc);
      if (explicacion) td.append(explicacion);
    }
  } else {
    if (alerta.igual_a) {
      td.append(crear("div", "Igual a " + alerta.igual_a + ", que el agente " +
                      "ya había atendido: no la analizó de nuevo.", "nota"));
    }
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
  td.append(crear("div", "Decidió: " + b.decidido_por + ", en modo " + NOMBRES[b.modo], "nota"));
  return td;
}

// Dibuja la lista de alertas.
function dibujarAlertas(alertas, doc) {
  const filas = document.getElementById("filas");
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
              celdaAnalisis(alerta, doc), celdaBloqueo(alerta));
    filas.append(tr);
  }
  document.getElementById("pie").textContent = alertas.length === 0
    ? "Todavía no hay alertas."
    : "Alertas recibidas: " + alertas.length + ". Se muestran las " +
      visibles.length + " más recientes. La lista se actualiza sola cada 2 segundos.";
}

// Pide a la API su estado, el modo, la documentación, las alertas y las
// respuestas, y dibuja la página.
async function actualizar() {
  try {
    const salud = await (await fetch("/estado")).json();
    const doc = await (await fetch("/documentacion")).json();
    const modelo = salud.modelo === "configurado"
      ? "Modelo configurado: " + salud.modelo_activo
      : "Modelo: " + (salud.modelo || "sin dato");
    const documentacion = doc.version
      ? "Documentación: " + doc.version + ", " + doc.textos.length + " textos"
      : "Documentación: sin descargar";
    document.getElementById("estado").replaceChildren(
      crear("span", modelo), crear("span", documentacion));
    const modo = await (await fetch("/modo")).json();
    dibujarModo(modo);
    const r = await fetch("/alertas");
    const alertas = await r.json();
    if (!r.ok) { avisar(alertas.mensaje); return; }
    dibujarEsperan(alertas, doc, modo.modo);
    dibujarAlertas(alertas, doc);
    dibujarRespuestas(await (await fetch("/respuestas")).json());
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


@app.get("/explicar")
def explicar(alerta_id: str):
    """Pide a la API la explicación de una alerta con la documentación."""
    return pedir("POST", ruta_de(alerta_id, "/explicacion"))


@app.get("/documentacion")
def documentacion():
    """Pide a la API qué documentación de Suricata tiene descargada."""
    return pedir("GET", "/documentacion")


@app.get("/modo")
def modo():
    """Pide a la API el modo de decisión vigente."""
    return pedir("GET", "/modo")


@app.post("/modo")
def cambiar_modo(modo: str):
    """Envía a la API el modo de decisión que eligió una persona."""
    return pedir("PUT", "/modo", {"modo": modo})


@app.get("/respuestas")
def respuestas():
    """Pide a la API el registro de respuestas."""
    return pedir("GET", "/respuestas")

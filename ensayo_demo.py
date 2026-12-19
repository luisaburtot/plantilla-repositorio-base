"""Ensaya la demo de la defensa: lo que dices y lo que debe verse.

Uso:
    python ensayo_demo.py              # ensaya y mide el tiempo
    python ensayo_demo.py --respaldo   # escribe docs/demo_respaldo.md
    python ensayo_demo.py --comprobar  # falla si el respaldo es viejo
Se ejecuta desde la raiz del repositorio, con los puertos 8000 y 8001
libres.

La demo recorre siete pasos contra el servicio real: arranca una copia con
la clave de Gemini del archivo .env (puerto 8000) y otra sin clave (puerto
8001), para el ultimo paso. Los pasos 2 y 3 consultan a Gemini, asi que el
agente es el de verdad. El respaldo se compara por el estado y los
fragmentos clave de cada paso, no por el texto que redacta Gemini, que
cambia en cada analisis, igual que docs/api.md.
"""

import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import textwrap
import time
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import dotenv_values

from medir_guion import PALABRAS_POR_MINUTO, palabras

RESPALDO = Path("docs/demo_respaldo.md")
PUERTOS = {"con_modelo": 8000, "sin_modelo": 8001}
WINDOWS = os.name == "nt"
MINUTOS_DE_DEMO = 2
SEGUNDOS_POR_PASO = 8
# Tope de una respuesta. Un analisis consulta a Gemini y tarda segundos.
TOPE_DE_RESPUESTA = 30.0
# Variables del archivo .env, sin las vacias. Traen la clave de Gemini.
ENV = {k: v for k, v in dotenv_values(".env").items() if v}


def consulta(ruta):
    return {"metodo": "POST", "ruta": ruta}


PASOS = [
    {
        "id": "PASO-1", "titulo": "Servicio vivo",
        "dices": "Pregunto si el servicio esta sano: responde ok, con "
        "Gemini configurado y en modo supervisado.",
        "servidor": "con_modelo",
        "peticion": {"metodo": "GET", "ruta": "/salud"},
        "estado": 200,
        "contiene": ['"modelo":"configurado"', '"modo":"supervisado"'],
    },
    {
        "id": "PASO-2", "titulo": "Una alerta con su fuente",
        "dices": "Analizo la alerta A-001: el agente consulta a Gemini, "
        "propone bloquear y cita P-01.",
        "servidor": "con_modelo",
        "peticion": consulta("/alertas/A-001/analisis"),
        "estado": 200,
        "contiene": ['"accion":"bloquear"', "P-01.md"],
    },
    {
        "id": "PASO-3", "titulo": "Una firma sin procedimiento se escala",
        "dices": "Analizo la A-009, sin procedimiento: el agente no "
        "inventa y la escala.",
        "servidor": "con_modelo",
        "peticion": consulta("/alertas/A-009/analisis"),
        "estado": 200,
        "contiene": ['"accion":"escalar"', '"fuentes":[]'],
    },
    {
        "id": "PASO-4", "titulo": "Un error uniforme",
        "dices": "Pido una alerta que no existe: el error trae un codigo "
        "y un mensaje.",
        "servidor": "con_modelo",
        "peticion": consulta("/alertas/A-999/analisis"),
        "estado": 404,
        "contiene": ['"codigo":"no_encontrado"'],
    },
    {
        "id": "PASO-5", "titulo": "El agente decide en automatico",
        "dices": "Paso a automatico: el agente aprueba solo el bloqueo "
        "de A-001.",
        "servidor": "con_modelo",
        "peticion": {
            "metodo": "PUT", "ruta": "/modo",
            "json": {"modo": "automatico"},
        },
        "estado": 200,
        "contiene": ['"modo":"automatico"'],
    },
    {
        "id": "PASO-6", "titulo": "La decision la tomo el agente",
        "dices": "Leo el registro: ese bloqueo lo aprobo el agente, no "
        "una persona.",
        "servidor": "con_modelo",
        "peticion": {"metodo": "GET", "ruta": "/respuestas"},
        "estado": 200,
        "contiene": ['"decidido_por":"agente"'],
    },
    {
        "id": "PASO-7", "titulo": "Una falla honesta sin modelo",
        "dices": "Arranco otra copia sin clave: responde 503 y dice por "
        "que.",
        "servidor": "sin_modelo",
        "peticion": consulta("/alertas/A-001/analisis"),
        "estado": 503,
        "contiene": ["modelo_no_disponible"],
    },
]


def puerto_libre(puerto):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", puerto)) != 0


def pedir(puerto, peticion):
    """Devuelve (estado, texto, segundos); un 4xx/5xx no lanza."""
    cuerpo = peticion.get("json")
    datos = json.dumps(cuerpo).encode() if cuerpo else None
    url = f"http://127.0.0.1:{puerto}{peticion['ruta']}"
    pedido = urllib.request.Request(
        url, data=datos, method=peticion["metodo"],
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(pedido, timeout=40) as r:
            estado, texto = r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        estado, texto = e.code, e.read().decode()
    return estado, texto, time.perf_counter() - t0


def detener(proceso):
    """Cierra el servicio y todo lo que arranco para dejarlo en marcha."""
    if WINDOWS:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proceso.pid)],
            capture_output=True,
        )
    else:
        proceso.terminate()
    proceso.wait()


def orden_del_servicio(puerto):
    """Orden que arranca el servicio con el Python que ejecuta el ensayo."""
    return [
        sys.executable, "-m", "uvicorn", "servicio.main:app",
        "--port", str(puerto),
    ]


def arrancar(clave, decisiones):
    """Arranca una copia del servicio; sin_modelo va sin la clave."""
    entorno = dict(os.environ)
    entorno.update(ENV)
    # La demo empieza en supervisado y sin vigilancia, pase lo que pase
    # diga el .env, para que los pasos sean siempre los mismos.
    entorno["MODO_DECISION"] = "supervisado"
    entorno["VIGILANCIA"] = "no"
    # Cada copia escribe sus decisiones en un archivo propio y nuevo, para
    # no arrastrar un bloqueo de una corrida anterior.
    entorno["RUTA_DECISIONES"] = decisiones
    if clave == "sin_modelo":
        entorno.pop("GEMINI_API_KEY", None)
    puerto = PUERTOS[clave]
    proceso = subprocess.Popen(
        orden_del_servicio(puerto), env=entorno,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(40):
        try:
            pedir(puerto, {"metodo": "GET", "ruta": "/salud"})
            return proceso
        except OSError:
            time.sleep(0.5)
    detener(proceso)
    return None


def evaluar(paso, estado, texto, segundos):
    if estado != paso["estado"]:
        return False, f"estado {estado} y se esperaba {paso['estado']}"
    faltan = [c for c in paso["contiene"] if c not in texto]
    if faltan:
        return False, f"la respuesta no contiene {faltan[0]}"
    if segundos > TOPE_DE_RESPUESTA:
        tope = f"{TOPE_DE_RESPUESTA:.0f}"
        return False, f"tardo {segundos:.1f} s y el tope es {tope}"
    return True, f"estado {estado}: {texto[:48]}"


def segundos_de_habla(paso):
    return palabras(paso["dices"]) / PALABRAS_POR_MINUTO * 60


def ensayar(servidores):
    """Recorre los pasos; devuelve un resultado por cada uno y los tiempos."""
    resultados, habla, servicio = [], 0.0, 0.0
    for paso in PASOS:
        puerto = PUERTOS[paso["servidor"]]
        if servidores.get(paso["servidor"]) is None:
            ok, evidencia = False, f"no arranco el servicio ({puerto})"
            estado, cuerpo = 0, ""
        else:
            try:
                estado, cuerpo, seg = pedir(puerto, paso["peticion"])
                ok, evidencia = evaluar(paso, estado, cuerpo, seg)
            except OSError as error:
                # Sin respuesta del servicio el paso falla y el ensayo sigue.
                estado, cuerpo, seg = 0, "", 0.0
                ok, evidencia = False, f"el servicio no respondio: {error}"
            servicio += seg
        habla += segundos_de_habla(paso)
        resultados.append(
            {
                "id": paso["id"], "titulo": paso["titulo"], "ok": ok,
                "evidencia": evidencia, "estado": estado, "cuerpo": cuerpo,
            }
        )
    return resultados, habla, servicio


def tiempo(habla, servicio):
    """Hablar no basta: cada paso pide escribir y mirar."""
    manos = len(PASOS) * SEGUNDOS_POR_PASO
    total, tope = habla + manos + servicio, MINUTOS_DE_DEMO * 60
    return total <= tope, (
        f"{total:.0f} s en total ({habla:.0f} s hablando, "
        f"{manos} s de teclado, {servicio:.1f} s de servicio) y "
        f"caben {tope} s"
    )


def firma(resultados):
    """Lo estable de una corrida: el estado de cada paso y si cumplio."""
    return [(r["id"], r["estado"], r["ok"]) for r in resultados]


def huella(resultados):
    texto = json.dumps(firma(resultados), sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def documento(resultados):
    lineas = [
        "# Respaldo de la demo", "",
        "Si la demo falla en vivo, muestra esta pagina: es lo que",
        "devolvio cada paso la ultima vez que se ensayo. El texto que",
        "redacta Gemini cambia en cada analisis; lo que se comprueba es el",
        "estado y los fragmentos clave de cada paso.", "",
        f"Huella del respaldo: {huella(resultados)}", "",
    ]
    for paso, r in zip(PASOS, resultados):
        p = paso["peticion"]
        pide = f"{p['metodo']} {p['ruta']}"
        if p.get("json"):
            pide += " con " + json.dumps(p["json"], ensure_ascii=False)
        lineas += [
            f"## {paso['id']} {paso['titulo']}", "",
            "Que dices: " + paso["dices"], "",
            f"Peticion: `{pide}`", "",
            f"Respuesta ({r['estado']}):", "", "```", r["cuerpo"], "```", "",
        ]
    return "\n".join(lineas).rstrip() + "\n"


def respuestas_guardadas(texto):
    """[(estado, cuerpo)] de cada paso, leidos de la pagina del respaldo."""
    patron = re.compile(
        r"^Respuesta \((\d+)\):\n\n```\n(.*?)\n```$", re.M | re.S
    )
    return [(int(e), cuerpo) for e, cuerpo in patron.findall(texto)]


def respaldo_vigente(texto):
    """Cada respuesta guardada trae el estado y los textos de su paso."""
    guardadas = respuestas_guardadas(texto)
    if len(guardadas) != len(PASOS):
        return False
    for paso, (estado, cuerpo) in zip(PASOS, guardadas):
        if estado != paso["estado"]:
            return False
        if any(c not in cuerpo for c in paso["contiene"]):
            return False
    return True


def imprimir(id_, nombre, ok, evidencia):
    marca = "PASA " if ok else "FALLA"
    linea = f"{marca} {id_} {nombre} -> {evidencia}"
    print(textwrap.fill(linea, 70, subsequent_indent="      "))


def huella_guardada(texto):
    for linea in texto.splitlines():
        if linea.startswith("Huella del respaldo:"):
            return linea.split(":", 1)[1].strip()
    return ""


def main(argumentos):
    ocupados = [p for p in PUERTOS.values() if not puerto_libre(p)]
    if ocupados:
        print(f"los puertos {ocupados} estan ocupados; detiene lo que "
              "los usa")
        return 1
    decisiones = {
        "con_modelo": "registros/demo_con_modelo.jsonl",
        "sin_modelo": "registros/demo_sin_modelo.jsonl",
    }
    for ruta in decisiones.values():
        archivo = Path(ruta)
        archivo.parent.mkdir(exist_ok=True)
        archivo.unlink(missing_ok=True)
    servidores = {c: arrancar(c, decisiones[c]) for c in PUERTOS}
    try:
        resultados, habla, servicio = ensayar(servidores)
        for r in resultados:
            imprimir(r["id"], r["titulo"], r["ok"], r["evidencia"])
        ok_t, ev_t = tiempo(habla, servicio)
        imprimir("TIEMPO", "la demo cabe", ok_t, ev_t)
        cumplidas = sum(r["ok"] for r in resultados) + ok_t
        total = len(resultados) + 1
        print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
        if cumplidas != total:
            return 1
    finally:
        for proceso in servidores.values():
            if proceso is not None:
                detener(proceso)
    texto = documento(resultados)
    if "--comprobar" in argumentos:
        if not RESPALDO.exists():
            print(f"{RESPALDO} no existe: ejecuta python ensayo_demo.py "
                  "--respaldo")
            return 1
        guardado = RESPALDO.read_text(encoding="utf-8")
        al_dia = huella_guardada(guardado) == huella(resultados)
        if not al_dia or not respaldo_vigente(guardado):
            print(f"{RESPALDO} esta desactualizado: ejecuta "
                  "python ensayo_demo.py --respaldo")
            return 1
        print(f"{RESPALDO} esta al dia con la demo")
    elif "--respaldo" in argumentos:
        RESPALDO.write_text(texto, encoding="utf-8")
        print(f"escrito {RESPALDO}: {len(PASOS)} pasos")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Sigue el README al pie de la letra sobre un clon limpio.

Uso:
    python probar_en_frio.py

Se ejecuta desde la raíz del repositorio, con todo guardado en git: solo lo
que está en un commit llega al clon. Clona el repositorio en una carpeta
temporal y hace allí lo que el README del clon dice: instala, ejecuta las
pruebas, crea el archivo .env, arranca el servicio sin Docker y pide un
análisis. Necesita el puerto 8000 libre y tarda unos minutos, porque
instala las librerías de nuevo.

La clave no está en git. El servicio del clon recibe, en memoria, las
variables del archivo .env de esta carpeta y las del entorno, como si quien
sigue el README hubiera escrito ahí su clave. El análisis hace una consulta
a Gemini.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import dotenv_values

from verificar_readme import README, cuerpo_de

WINDOWS = os.name == "nt"
PUERTO = 8000
# Alerta de prueba que se analiza y procedimiento que debe citar.
ALERTA = "A-001"
FUENTE = "P-01.md"
# Segundos que se espera el análisis, que incluye la consulta a Gemini.
ESPERA_ANALISIS = 60


def lineas_de_codigo(texto, clave, contiene=None):
    """Líneas del primer bloque de código de la sección `clave`."""
    cuerpo = cuerpo_de(texto, clave)
    for bloque in cuerpo.split("```")[1::2]:
        lineas = [l.strip() for l in bloque.splitlines()[1:]]
        lineas = [l for l in lineas if l and not l.startswith("#")]
        if contiene is None or any(contiene in l for l in lineas):
            return lineas
    return []


def ejecutar(orden, carpeta, entorno):
    r = subprocess.run(
        orden, shell=True, cwd=carpeta, env=entorno,
        capture_output=True, text=True, encoding="utf-8",
        errors="replace",
    )
    texto = r.stdout + r.stderr
    salida = [l for l in texto.splitlines() if l.strip()]
    return r.returncode, (salida[-1][:110] if salida else "")


def carpeta_scripts(venv):
    """Donde el entorno virtual deja pip y uvicorn."""
    return venv / ("Scripts" if WINDOWS else "bin")


def detener(proceso):
    """Cierra el servicio y todo lo que arrancó para dejarlo en marcha."""
    if WINDOWS:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proceso.pid)],
            capture_output=True,
        )
    else:
        proceso.terminate()
    proceso.wait()


def puerto_libre():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PUERTO)) != 0


def pedir(ruta, metodo="GET", espera=5):
    """Devuelve el estado y el JSON de la respuesta del servicio."""
    peticion = urllib.request.Request(
        f"http://127.0.0.1:{PUERTO}{ruta}", method=metodo
    )
    try:
        with urllib.request.urlopen(peticion, timeout=espera) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as error:
        # Una respuesta de error también trae su JSON.
        return error.code, json.load(error)


def esperar_salud():
    for _ in range(40):
        try:
            return pedir("/salud")[1]
        except OSError:
            time.sleep(0.5)
    return None


def crear_env(texto, clon):
    """Hace la copia que manda la sección de configuración del README.

    Devuelve el nombre del archivo creado, o None si el README no la trae.
    """
    cuerpo = cuerpo_de(texto, "configuracion")
    for linea in cuerpo.replace("`", "\n").splitlines():
        partes = linea.split()
        if len(partes) == 3 and partes[0] == "cp":
            shutil.copy(clon / partes[1], clon / partes[2])
            return partes[2]
    return None


def paso(resultados, id_, nombre, ok, evidencia):
    resultados.append((id_, nombre, ok, evidencia))
    marca = "PASA " if ok else "FALLA"
    linea = f"{marca} {id_} {nombre} -> {evidencia}"
    print(textwrap.fill(linea, 70, subsequent_indent="      "))
    return ok


def recorrido(resultados):
    # Las variables del archivo .env de esta carpeta, sin las vacías. La
    # clave puede venir también del entorno.
    propias = {k: v for k, v in dotenv_values(".env").items() if v}
    hay_clave = bool(
        propias.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
    )
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        clon = Path(tmp) / "proyecto"
        r = subprocess.run(
            ["git", "clone", "--quiet", ".", str(clon)],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace",
        )
        archivos = subprocess.run(
            ["git", "ls-files"], cwd=clon, capture_output=True,
            text=True, encoding="utf-8", errors="replace",
        ).stdout.split()
        if not paso(resultados, "FRIO-1", "clon limpio",
                    r.returncode == 0 and bool(archivos),
                    f"{len(archivos)} archivos llegan desde git"):
            return
        # El README que se sigue es el del clon, no el de esta carpeta.
        texto = (clon / README).read_text(encoding="utf-8")
        # Los comandos encuentran primero los programas del entorno
        # virtual que el propio README manda crear en el clon.
        entorno = dict(os.environ)
        scripts = carpeta_scripts(clon / ".venv")
        entorno["PATH"] = f"{scripts}{os.pathsep}" + entorno["PATH"]
        entorno.pop("PYTHONPATH", None)
        entorno.pop("VIRTUAL_ENV", None)
        entorno["PYTHONUTF8"] = "1"
        # Sin el aviso de versión nueva que pip agrega al final de su
        # salida: la última línea es la del propio comando.
        entorno["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
        # La línea que activa el entorno no se ejecuta: ya lo hace el PATH.
        pasos = [
            l for l in lineas_de_codigo(texto, "instalacion")
            if not l.startswith(("source", ".venv\\"))
        ]
        if not pasos:
            paso(resultados, "FRIO-2", "instalacion", False,
                 "el README no trae comandos de instalacion")
            return
        for orden in pasos:
            codigo, ultima = ejecutar(orden, clon, entorno)
            if codigo != 0:
                paso(resultados, "FRIO-2", "instalacion", False,
                     f"{orden!r} termina con {codigo}: {ultima}")
                return
        paso(resultados, "FRIO-2", "instalacion", True,
             f"{len(pasos)} comandos del README terminaron bien")
        # Las pruebas se ejecutan sin clave: las que consultan a Gemini
        # se saltan.
        sin_clave = {
            k: v for k, v in entorno.items() if k != "GEMINI_API_KEY"
        }
        prueba = "python -m pytest -q"
        codigo, ultima = ejecutar(prueba, clon, sin_clave)
        paso(resultados, "FRIO-3", "pruebas", codigo == 0, ultima)
        arranque = lineas_de_codigo(texto, "arrancar", "uvicorn")
        if not arranque:
            paso(resultados, "FRIO-4", "arranque", False,
                 "el README no dice como arrancar sin Docker")
            return
        if crear_env(texto, clon) is None:
            paso(resultados, "FRIO-4", "arranque", False,
                 "el README no dice como crear el archivo .env")
            return
        if not puerto_libre():
            paso(resultados, "FRIO-4", "arranque", False,
                 f"el puerto {PUERTO} esta ocupado; detiene lo que "
                 "lo usa")
            return
        orden = arranque[0] if WINDOWS else "exec " + arranque[0]
        # El servicio recibe las variables de esta carpeta; el archivo
        # .env del clon no las cambia, porque ya están definidas.
        servidor = subprocess.Popen(
            orden, shell=True, cwd=clon, env={**entorno, **propias},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            salud = esperar_salud()
            paso(resultados, "FRIO-4", "arranque", salud is not None,
                 f"/salud responde {salud}" if salud else
                 "el servicio no respondio en 20 segundos")
            if not salud:
                return
            if not hay_clave:
                paso(resultados, "FRIO-5", "analisis", False,
                     "no hay GEMINI_API_KEY en el archivo .env de esta "
                     "carpeta ni en el entorno: sin clave no hay analisis")
                return
            estado, r = pedir(
                f"/alertas/{ALERTA}/analisis", "POST", ESPERA_ANALISIS
            )
            if estado != 200:
                paso(resultados, "FRIO-5", "analisis", False,
                     f"estado {estado}: {r.get('codigo')}")
                return
            ok = FUENTE in r.get("fuentes", [])
            paso(resultados, "FRIO-5", "analisis", ok,
                 f"accion {r.get('accion')}, fuentes {r.get('fuentes')}")
        finally:
            detener(servidor)


def main():
    resultados = []
    recorrido(resultados)
    cumplidas = sum(ok for _, _, ok, _ in resultados)
    print(f"\n{cumplidas} de {len(resultados)} pasos cumplidos")
    todos = len(resultados) == 5 and cumplidas == 5
    return 0 if todos else 1


if __name__ == "__main__":
    sys.exit(main())

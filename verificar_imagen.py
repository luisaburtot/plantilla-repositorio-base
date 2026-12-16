"""Ejecuta la imagen del servicio y comprueba cómo se comporta el contenedor.

Arranca un contenedor de la imagen en el puerto 8099, hace seis
comprobaciones y lo elimina siempre al terminar: que la imagen exista, que
el contenedor responda en /salud, que no corra como administrador, que no
tenga claves ni la carpeta .git dentro, que pase la tabla de casos de
casos.py y que Docker lo declare sano.

El contenedor recibe la clave y el modelo del archivo .env, porque los
casos que piden un análisis llaman a Gemini.

Ejecutar desde la raíz del repositorio, con Docker en marcha:
    python verificar_imagen.py                       (analista-alertas/api:0.4)
    python verificar_imagen.py analista-alertas:0.2  (otra imagen)
Termina con código 0 si se cumplen las seis comprobaciones y con 1 si no.
"""
import subprocess
import sys
import time

import httpx2
from dotenv import load_dotenv

from casos import CASOS, ejecutar_caso

# Carga las variables del archivo .env, entre ellas la clave.
load_dotenv()

# Imagen a verificar: el primer argumento o, si no se da, la del servicio.
IMAGEN = sys.argv[1] if len(sys.argv) > 1 else "analista-alertas/api:0.4"
# Nombre y puerto del contenedor que crea este script.
NOMBRE = "verificacion-imagen"
PUERTO = 8099
BASE = f"http://127.0.0.1:{PUERTO}"


def docker(*args):
    """Ejecuta un comando de docker; devuelve su código y su salida."""
    r = subprocess.run(
        ["docker", *args], capture_output=True, text=True
    )
    return r.returncode, (r.stdout + r.stderr).strip()


def arrancar():
    """Arranca el contenedor en segundo plano, con el puerto publicado."""
    publicar = f"{PUERTO}:8000"
    # Con "-e NOMBRE", sin valor, Docker toma la variable del entorno de
    # este script: la clave no queda escrita en el comando.
    docker(
        "run", "-d", "--name", NOMBRE, "-p", publicar,
        "-e", "GEMINI_API_KEY", "-e", "AI_MODEL", IMAGEN,
    )


def esperar(url, segundos=20):
    """Espera a que la dirección responda 200; False si no lo hace."""
    limite = time.time() + segundos
    while time.time() < limite:
        try:
            if httpx2.get(url, timeout=2).status_code == 200:
                return True
        except httpx2.HTTPError:
            pass
        time.sleep(0.5)
    return False


def existe_imagen():
    """IMG-1: la imagen existe en este equipo."""
    codigo, _ = docker("image", "inspect", IMAGEN)
    if codigo != 0:
        return False, f"no existe la imagen {IMAGEN}"
    return True, f"imagen {IMAGEN}"


def responde_salud():
    """IMG-2: el contenedor responde en /salud."""
    esperado = esperar(BASE + "/salud")
    return esperado, f"GET /salud en el puerto {PUERTO}"


def usuario_comun():
    """IMG-3: el proceso no corre como el usuario 0, el administrador."""
    _, uid = docker("exec", NOMBRE, "id", "-u")
    return uid != "0", f"uid del proceso: {uid}"


def sin_claves():
    """IMG-4: en /app no hay archivo .env ni carpeta .git."""
    _, listado = docker("exec", NOMBRE, "ls", "-a", "/app")
    archivos = listado.split()
    ok = ".env" not in archivos and ".git" not in archivos
    return ok, f"contenido de /app: {archivos}"


def casos_pasan():
    """IMG-5: todos los casos de la tabla se cumplen contra el contenedor."""
    with httpx2.Client(base_url=BASE, timeout=60) as cliente:
        resultados = [ejecutar_caso(cliente, c) for c in CASOS]
    bien = sum(1 for ok, _, _ in resultados if ok)
    return bien == len(CASOS), f"{bien} de {len(CASOS)} casos"


def con_salud():
    """IMG-6: Docker declara sano al contenedor."""
    plantilla = (
        "{{if .State.Health}}{{.State.Health.Status}}"
        "{{else}}sin healthcheck{{end}}"
    )
    # Espera hasta 20 segundos a que termine la primera comprobación.
    for _ in range(20):
        _, estado = docker("inspect", "-f", plantilla, NOMBRE)
        if estado in ("healthy", "sin healthcheck"):
            break
        time.sleep(1)
    return estado == "healthy", f"estado de salud: {estado}"


# Cada comprobación: identificador, descripción y la función que la hace.
COMPROBACIONES = [
    ("IMG-1", "la imagen existe", existe_imagen),
    ("IMG-2", "el contenedor responde en /salud", responde_salud),
    ("IMG-3", "no corre como administrador", usuario_comun),
    ("IMG-4", "sin claves ni git dentro", sin_claves),
    ("IMG-5", "la tabla de casos pasa", casos_pasan),
    ("IMG-6", "el contenedor se declara sano", con_salud),
]


def ejecutar():
    """Corre las comprobaciones y elimina el contenedor al terminar."""
    cumplidas = 0
    try:
        # Quita un contenedor anterior con el mismo nombre, si quedó.
        docker("rm", "-f", NOMBRE)
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            # El contenedor arranca después de comprobar que la imagen existe.
            if i == 1:
                arrancar()
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error!r}"
            estado = "PASA " if ok else "FALLA"
            print(f"{estado} {id_} {descripcion} -> {evidencia}")
            cumplidas += 1 if ok else 0
            # Sin imagen no hay nada más que comprobar.
            if i == 0 and not ok:
                break
    finally:
        docker("rm", "-f", NOMBRE)
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)

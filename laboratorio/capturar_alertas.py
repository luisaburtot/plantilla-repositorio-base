"""Captura en el laboratorio las alertas de prueba del detector de intrusos.

Levanta la víctima, el atacante y Suricata, lanza desde el atacante las
peticiones de prueba, espera las alertas que Suricata escribe en su
registro eve.json y las guarda en datos/alertas_prueba/eve.json. Al
terminar apaga lo que levantó.

Usa los dos archivos de composición con un nombre de proyecto propio,
"captura", para no tocar los contenedores de la solución. La red del
laboratorio es la misma, así que la solución no puede estar levantada con
su laboratorio mientras se captura.

Las peticiones de prueba son 10 y cada una activa una regla:
  - 4 peticiones a la página /admin de la víctima (firma 1000001);
  - 4 pings a la víctima (firma 1000002);
  - 2 peticiones al archivo /.git/config (firma 1000009).

Usa solo la librería estándar. Necesita Docker con Docker Compose.
Ejecutar desde la raíz del repositorio:
    python laboratorio/capturar_alertas.py
Termina con código 1 si la captura no resulta como se espera.
"""
import json
import os
import subprocess
import sys
import time

# Comando base para manejar el laboratorio de la captura.
COMPOSE = [
    "docker", "compose", "-p", "captura",
    "-f", "compose.yaml", "-f", "laboratorio/compose.yaml",
]

# Servicios que necesita la captura.
SERVICIOS = ["victima", "atacante", "suricata"]

# Registro que escribe Suricata dentro de su contenedor.
EVE = "/var/log/suricata/eve.json"

# Archivo donde quedan las alertas de prueba.
SALIDA = "datos/alertas_prueba/eve.json"

# Direcciones fijas de los dos equipos del laboratorio.
ATACANTE = "172.31.250.10"
VICTIMA = "172.31.250.20"

# Cuántas alertas debe producir cada firma.
ESPERADAS = {1000001: 4, 1000002: 4, 1000009: 2}


def compose(*argumentos):
    """Ejecuta docker compose sobre el laboratorio y devuelve el resultado."""
    # Sin entrada (DEVNULL), para que ningún comando lea del teclado.
    return subprocess.run(
        COMPOSE + list(argumentos),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
    )


def en(servicio, *comando):
    """Ejecuta un comando dentro de un contenedor del laboratorio."""
    return compose("exec", "-T", servicio, *comando)


def pedir(ruta):
    """El atacante pide una página a la víctima.

    Las páginas de prueba no existen en la víctima, así que el comando
    termina con error; lo que importa es que la petición viaje por la red.
    """
    en(
        "atacante", "wget", "-q", "-T", "5", "-O", "/dev/null",
        "http://victima" + ruta,
    )


def leer_alertas():
    """Devuelve las líneas de alerta que Suricata lleva escritas."""
    registro = en("suricata", "cat", EVE).stdout
    return [
        linea for linea in registro.splitlines()
        if '"event_type":"alert"' in linea
    ]


def esperar_suricata(segundos):
    """Espera hasta que Suricata avise que empezó a observar la red.

    Devuelve False si se acaba el tiempo o si su contenedor se detuvo.
    """
    limite = time.time() + segundos
    while time.time() < limite:
        resultado = compose("logs", "suricata")
        if "Engine started" in resultado.stdout + resultado.stderr:
            return True
        # Con el contenedor detenido no tiene sentido seguir esperando.
        en_marcha = compose("ps", "--services", "--status", "running")
        if "suricata" not in en_marcha.stdout.split():
            return False
        time.sleep(1)
    return False


def esperar_alertas(cantidad, segundos):
    """Espera hasta que haya al menos esa cantidad de alertas."""
    limite = time.time() + segundos
    while time.time() < limite:
        if len(leer_alertas()) >= cantidad:
            return True
        time.sleep(0.5)
    return False


def mostrar_registro_suricata():
    """Imprime las últimas líneas que mostró Suricata, para diagnosticar."""
    resultado = compose("logs", "--tail", "30", "suricata")
    print(resultado.stdout + resultado.stderr)


def capturar():
    """Hace la captura completa. Devuelve True si quedó guardada."""
    print("1. Levantando el laboratorio")
    # Sin capturar la salida, para que se vea la descarga de las imágenes.
    arranque = subprocess.run(
        COMPOSE + ["up", "-d"] + SERVICIOS, stdin=subprocess.DEVNULL
    )
    if arranque.returncode != 0:
        print(
            "El laboratorio no levantó. Si la solución está levantada con "
            "su laboratorio, apágala antes de capturar."
        )
        return False

    print("2. Esperando a que Suricata empiece a observar la red")
    if not esperar_suricata(60):
        print("Suricata no quedó observando la red. Su registro:")
        mostrar_registro_suricata()
        return False

    # La página principal sí existe: sirve para saber si la víctima
    # responde al atacante.
    inicio_web = en(
        "atacante", "wget", "-q", "-T", "5", "-O", "/dev/null",
        "http://victima/",
    )
    if inicio_web.returncode != 0:
        print("La víctima no responde al atacante:", inicio_web.stderr)
        return False

    print("3. Primera petición: se mide cuánto tarda en aparecer su alerta")
    inicio = time.time()
    pedir("/admin")
    if not esperar_alertas(1, 30):
        print("La alerta no apareció en 30 segundos. Registro de Suricata:")
        mostrar_registro_suricata()
        return False
    demora = time.time() - inicio
    print(f"   la alerta apareció {demora:.1f} s después de la petición")

    print("4. Resto de las peticiones de prueba")
    for _ in range(3):
        pedir("/admin")
    for _ in range(4):
        en("atacante", "ping", "-c", "1", "-W", "2", "victima")
    for _ in range(2):
        pedir("/.git/config")

    total = sum(ESPERADAS.values())
    esperar_alertas(total, 30)
    # Un par de segundos más, por si llegara alguna alerta de sobra.
    time.sleep(2)
    lineas = leer_alertas()
    alertas = [json.loads(linea) for linea in lineas]

    print("5. Alertas capturadas")
    conteo = {}
    for alerta in alertas:
        firma = alerta["alert"]["signature_id"]
        conteo[firma] = conteo.get(firma, 0) + 1
        print(
            "  ", alerta["timestamp"][:19], firma,
            "severidad", alerta["alert"]["severity"],
            alerta["src_ip"], "->", alerta["dest_ip"],
            alerta["alert"]["signature"],
        )

    # La captura sirve solo si trae justo las alertas esperadas, y todas
    # del atacante hacia la víctima.
    if conteo != ESPERADAS:
        print(f"Se esperaba {ESPERADAS} y se obtuvo {conteo}.")
        mostrar_registro_suricata()
        return False
    for alerta in alertas:
        if alerta["src_ip"] != ATACANTE or alerta["dest_ip"] != VICTIMA:
            print("Hay una alerta con direcciones inesperadas.")
            return False

    # Se guardan las líneas tal como las escribió Suricata.
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(lineas) + "\n")
    print(f"6. Guardadas {len(lineas)} alertas en {SALIDA}")
    return True


if __name__ == "__main__":
    # Pase lo que pase, el laboratorio se apaga al terminar.
    try:
        correcto = capturar()
    finally:
        compose("down", "-v")
    sys.exit(0 if correcto else 1)

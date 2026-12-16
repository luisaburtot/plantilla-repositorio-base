"""Verifica la solución con su laboratorio, de principio a fin.

Levanta la solución con los dos archivos de composición y comprueba, con
tráfico real del laboratorio, que una alerta nueva llega a la API, que el
agente la analiza por su cuenta, que el bloqueo aprobado corta el tráfico
del atacante y que el corte termina solo al cumplirse el plazo. Lo hace en
los dos modos: en supervisado aprueba este script, por la interfaz, como lo
haría una persona; en automático aprueba el agente. Al terminar apaga la
composición y borra sus volúmenes, pase lo que pase.

El agente consulta a Gemini: hacen falta la clave en el archivo .env y
conexión a internet. Una ejecución completa hace dos consultas al modelo y
tarda unos cinco minutos, porque espera dos veces el plazo del bloqueo.

Uso: python verificar_laboratorio.py
Se ejecuta desde la raíz del repositorio, con los puertos 8000 y 8080 libres.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime

import httpx2

# Comando base: la solución más el laboratorio.
COMPOSE = [
    "docker", "compose",
    "-f", "compose.yaml",
    "-f", "laboratorio/compose.yaml",
]

# Direcciones que publica compose.yaml en este equipo.
API = "http://127.0.0.1:8000"
INTERFAZ = "http://127.0.0.1:8080"

# Dirección del atacante y firma de la petición a /admin, cuyo procedimiento
# autoriza el bloqueo automático.
ATACANTE = "172.31.250.10"
FIRMA = 1000001

# Datos que una comprobación deja para las siguientes.
DATOS = {}


def compose(*args, entorno=None):
    """Ejecuta docker compose y devuelve su código y todo lo que imprimió."""
    # Las variables de "entorno" se suman a las de este proceso y tienen
    # prioridad sobre las del archivo .env.
    variables = dict(os.environ, **(entorno or {}))
    r = subprocess.run(
        COMPOSE + list(args),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        env=variables,
    )
    return r.returncode, (r.stdout + r.stderr).strip()


def ultima_linea(texto):
    """Devuelve la última línea con contenido, recortada a 150 caracteres."""
    lineas = [ln for ln in texto.splitlines() if ln.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


def atacante_pide(ruta):
    """El atacante pide una página a la víctima. Dice si hubo respuesta."""
    codigo, _ = compose(
        "exec", "-T", "atacante",
        "wget", "-q", "-T", "2", "-O", "/dev/null", "http://victima" + ruta,
    )
    return codigo == 0


def alertas():
    """Pide a la API la lista de alertas."""
    return httpx2.get(API + "/alertas", timeout=10).json()


def esperar(condicion, segundos):
    """Espera a que la condición se cumpla. Devuelve lo que tardó, o None."""
    inicio = time.time()
    while time.time() - inicio < segundos:
        if condicion():
            return time.time() - inicio
        time.sleep(0.5)
    return None


def atacar_y_esperar_alerta():
    """Lanza la petición a /admin y espera su alerta en la API."""
    antes = len(alertas())
    inicio = time.time()
    # La página /admin no existe en la víctima: la petición viaja igual.
    atacante_pide("/admin")
    DATOS["ataque"] = inicio
    DATOS["alerta"] = None

    def llego():
        nuevas = [a for a in alertas()[antes:] if a["firma"] == FIRMA]
        if nuevas:
            DATOS["alerta"] = nuevas[0]["id"]
        return bool(nuevas)

    if esperar(llego, 10) is None:
        return None
    return time.time() - inicio


def alerta_actual():
    """Devuelve, de la lista de la API, la alerta que se está siguiendo."""
    for alerta in alertas():
        if alerta["id"] == DATOS.get("alerta"):
            return alerta
    return {"analisis": None, "bloqueo": None}


def momento(fecha):
    """Convierte una fecha en formato ISO en segundos del reloj."""
    return datetime.fromisoformat(fecha).timestamp()


def composicion_valida():
    """LAB-1: docker compose acepta los dos archivos juntos."""
    codigo, texto = compose("config", "--quiet")
    if codigo != 0:
        return False, ultima_linea(texto)
    return True, "compose.yaml y laboratorio/compose.yaml son validos"


def arranca(modo="supervisado"):
    """LAB-2: construye, levanta y espera a que todo esté en marcha."""
    codigo, texto = compose(
        "up", "-d", "--build", "--wait", "--wait-timeout", "300",
        entorno={"MODO_DECISION": modo},
    )
    if codigo != 0:
        return False, ultima_linea(texto)
    _, servicios = compose("ps", "--services", "--status", "running")
    return True, f"en marcha: {sorted(servicios.split())}"


def laboratorio_listo():
    """LAB-3: Suricata observa la red y la víctima responde al atacante."""

    def suricata_observa():
        return "Engine started" in compose("logs", "suricata")[1]

    if esperar(suricata_observa, 60) is None:
        return False, "Suricata no aviso que empezo a observar la red"
    if not atacante_pide("/"):
        return False, "la victima no responde al atacante"
    salud = httpx2.get(API + "/salud", timeout=10).json()
    return salud["modelo"] == "configurado", f"API: {salud}"


def alerta_en_vivo():
    """LAB-4 (CA-02): la alerta de una petición nueva llega en 10 segundos."""
    tardo = atacar_y_esperar_alerta()
    if tardo is None:
        return False, "la alerta no llego a la API en 10 s"
    return True, f"alerta {DATOS['alerta']} en la API a los {tardo:.1f} s"


def agente_analiza():
    """LAB-5: el agente analiza la alerta sin que nadie se lo pida."""
    tardo = esperar(lambda: alerta_actual()["analisis"] is not None, 90)
    if tardo is None:
        _, registro = compose("logs", "--no-log-prefix", "api")
        avisos = [ln for ln in registro.splitlines() if "vigilante" in ln]
        return False, f"sin analisis en 90 s; ultimo aviso: {avisos[-1:]}"
    analisis = alerta_actual()["analisis"]
    ok = analisis["accion"] == "bloquear" and "P-01.md" in analisis["fuentes"]
    return ok, (
        f"a los {time.time() - DATOS['ataque']:.0f} s del ataque: "
        f"gravedad {analisis['gravedad']}, accion {analisis['accion']}, "
        f"fuentes {analisis['fuentes']}"
    )


def pendiente_no_corta():
    """LAB-6 (RF-03): sin aprobación, el atacante sigue con respuesta."""
    bloqueo = alerta_actual()["bloqueo"] or {}
    responde = atacante_pide("/")
    ok = bloqueo.get("estado") == "pendiente" and responde
    return ok, (
        f"bloqueo {bloqueo.get('estado')}; el atacante recibe respuesta: "
        f"{responde}"
    )


def aprobar_corta():
    """LAB-7 (CA-12): aprobado el bloqueo, el corte llega en 10 segundos."""
    r = httpx2.post(
        INTERFAZ + "/decidir",
        params={"alerta_id": DATOS["alerta"], "decision": "aprobar"},
        timeout=60,
    )
    bloqueo = r.json()
    if r.status_code != 200 or bloqueo["estado"] != "aprobado":
        return False, f"estado {r.status_code}: {r.text[:80]}"
    DATOS["aprobado"] = momento(bloqueo["fecha"])
    tardo = esperar(lambda: not atacante_pide("/"), 10)
    if tardo is None:
        return False, "el atacante sigue recibiendo respuesta a los 10 s"
    return True, (
        f"aprobado por {bloqueo['decidido_por']}; sin respuesta a los "
        f"{time.time() - DATOS['aprobado']:.0f} s de la decision"
    )


def regla_en_nftables():
    """LAB-8: el bloqueador tiene la dirección en su conjunto de nftables."""
    _, texto = compose(
        "exec", "-T", "bloqueador",
        "nft", "list", "set", "inet", "bloqueador", "bloqueados",
    )
    elementos = [ln.strip() for ln in texto.splitlines() if "elements" in ln]
    ok = bool(elementos) and ATACANTE in elementos[0]
    return ok, elementos[0] if elementos else "el conjunto esta vacio"


def vence_solo():
    """LAB-9 (CA-13): a los 90 segundos de aprobado, vuelve la respuesta."""
    # A los 30 segundos el corte sigue.
    while time.time() - DATOS["aprobado"] < 30:
        time.sleep(1)
    cortado = not atacante_pide("/")
    while time.time() - DATOS["aprobado"] < 90:
        time.sleep(1)
    responde = atacante_pide("/")
    return cortado and responde, (
        f"a los 30 s sin respuesta: {cortado}; a los 90 s con respuesta: "
        f"{responde}"
    )


def decision_registrada():
    """LAB-10 (RNF-05): la decisión quedó en el registro de decisiones."""
    _, texto = compose(
        "exec", "-T", "api", "cat", "registros/decisiones.jsonl"
    )
    lineas = [ln for ln in texto.splitlines() if ln.startswith("{")]
    if not lineas:
        return False, "el registro de decisiones esta vacio"
    ultima = json.loads(lineas[-1])
    ok = (
        ultima.get("alerta_id") == DATOS["alerta"]
        and bool(ultima.get("fecha"))
        and ultima.get("modo") == DATOS["modo"]
        and ultima.get("decidido_por") == DATOS["decide"]
    )
    return ok, (
        f"{len(lineas)} linea(s); la ultima: {ultima.get('alerta_id')}, "
        f"{ultima.get('estado')}, modo {ultima.get('modo')}, por "
        f"{ultima.get('decidido_por')}, {ultima.get('fecha')}"
    )


def pasa_a_automatico():
    """LAB-11: la API se recrea en modo automático."""
    codigo, texto = compose(
        "up", "-d", "--wait", "--wait-timeout", "120", "api",
        entorno={"MODO_DECISION": "automatico"},
    )
    if codigo != 0:
        return False, ultima_linea(texto)
    salud = httpx2.get(API + "/salud", timeout=10).json()
    DATOS["modo"], DATOS["decide"] = "automatico", "agente"
    return salud["modo"] == "automatico", f"API: {salud}"


def agente_bloquea_solo():
    """LAB-12 (RF-04, CA-12): el agente aprueba y el corte llega solo."""
    tardo = atacar_y_esperar_alerta()
    if tardo is None:
        return False, "la alerta no llego a la API en 10 s"

    def decidido():
        return (alerta_actual()["bloqueo"] or {}).get("estado") == "aprobado"

    if esperar(decidido, 90) is None:
        return False, f"alerta {DATOS['alerta']}: sin bloqueo aprobado en 90 s"
    decidio = time.time() - DATOS["ataque"]
    bloqueo = alerta_actual()["bloqueo"]
    DATOS["aprobado"] = momento(bloqueo["fecha"])
    cortado = esperar(lambda: not atacante_pide("/"), 10) is not None
    ok = bloqueo["decidido_por"] == "agente" and cortado
    return ok, (
        f"alerta {DATOS['alerta']}: aprobado por {bloqueo['decidido_por']} a "
        f"los {decidio:.0f} s del ataque; el atacante queda sin respuesta: "
        f"{cortado}"
    )


def mostrar_registros():
    """Imprime las últimas líneas de cada servicio, para diagnosticar."""
    print("\nRegistros de los servicios, para diagnosticar:")
    for servicio in ("suricata", "bloqueador", "api"):
        _, texto = compose("logs", "--no-log-prefix", "--tail", "40", servicio)
        # Las consultas de salud de Docker se dejan fuera.
        lineas = [ln for ln in texto.splitlines() if "GET /salud" not in ln]
        print(f"--- {servicio}")
        for linea in lineas[-12:]:
            print("   ", linea[:200])


def baja_limpia():
    """LAB-15: después de apagar no queda ningún contenedor del proyecto."""
    compose("down", "-v")
    _, restantes = compose("ps", "-q")
    return restantes == "", "no queda ningun contenedor del proyecto"


# Cada comprobación: su identificador, lo que revisa y su función.
COMPROBACIONES = [
    ("LAB-1", "los dos archivos de composicion validos", composicion_valida),
    ("LAB-2", "la solucion y el laboratorio arrancan", arranca),
    ("LAB-3", "Suricata observa y hay clave", laboratorio_listo),
    ("LAB-4", "CA-02: la alerta nueva llega en vivo", alerta_en_vivo),
    ("LAB-5", "el agente la analiza por su cuenta", agente_analiza),
    ("LAB-6", "sin aprobacion no hay corte", pendiente_no_corta),
    ("LAB-7", "CA-12: aprobado, el trafico se corta", aprobar_corta),
    ("LAB-8", "la direccion esta en nftables", regla_en_nftables),
    ("LAB-9", "CA-13: el corte vence solo", vence_solo),
    ("LAB-10", "la decision queda registrada", decision_registrada),
    ("LAB-11", "la API pasa a modo automatico", pasa_a_automatico),
    ("LAB-12", "automatico: el agente bloquea solo", agente_bloquea_solo),
    ("LAB-13", "automatico: el corte vence solo", vence_solo),
    ("LAB-14", "automatico: la decision registrada", decision_registrada),
    ("LAB-15", "se apaga sin dejar restos", baja_limpia),
]


def ejecutar():
    """Ejecuta las comprobaciones en orden; imprime una línea por cada una."""
    DATOS["modo"], DATOS["decide"] = "supervisado", "persona"
    cumplidas = 0
    try:
        for i, (id_, descripcion, prueba) in enumerate(COMPROBACIONES):
            try:
                ok, evidencia = prueba()
            except Exception as error:
                ok, evidencia = False, f"error: {error!r}"
            estado = "PASA " if ok else "FALLA"
            print(f"{estado} {id_} {descripcion} -> {evidencia}", flush=True)
            cumplidas += 1 if ok else 0
            # Sin archivos válidos, sin servicios arrancados o sin clave,
            # el resto no se puede comprobar.
            if i <= 2 and not ok:
                break
    finally:
        # Si algo falló, antes de apagar se muestran los registros.
        if cumplidas != len(COMPROBACIONES):
            mostrar_registros()
        # La composición se apaga siempre, también si algo falló.
        compose("down", "-v")
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    # El código de salida es 0 solo si se cumplen todas.
    sys.exit(0 if ejecutar() else 1)

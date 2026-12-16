"""Bloqueador del laboratorio: corta el tráfico de las direcciones bloqueadas.

Comparte la red de la víctima. Al arrancar crea una tabla de nftables con
un conjunto de direcciones y una regla que descarta lo que llega desde
ellas. Después lee, una vez por segundo, el registro de decisiones que
escribe la API: por cada bloqueo aprobado agrega la dirección al conjunto
con un plazo y, cumplido el plazo, nftables la quita por sí mismo.

Usa solo la librería estándar. Necesita el permiso NET_ADMIN.
"""
import ipaddress
import json
import math
import subprocess
import sys
import time
from datetime import datetime, timezone

# Registro de decisiones: una línea JSON por decisión.
RUTA_DECISIONES = "/decisiones/decisiones.jsonl"

# Tabla del bloqueador: el conjunto de direcciones bloqueadas, cada una con
# su plazo, y la regla que descarta lo que llega desde ellas.
TABLA = """
table inet bloqueador {
    set bloqueados {
        type ipv4_addr
        flags timeout
    }
    chain entrada {
        type filter hook input priority 0; policy accept;
        ip saddr @bloqueados drop
    }
}
"""


def nft(*argumentos, entrada=None):
    """Ejecuta nft y devuelve el resultado."""
    return subprocess.run(
        ["nft", *argumentos], input=entrada, capture_output=True, text=True
    )


def preparar_tabla():
    """Crea la tabla del bloqueador. Devuelve False si nftables falla."""
    # Si quedó una tabla de un arranque anterior, se borra y se crea de
    # nuevo; las decisiones todavía vigentes se vuelven a aplicar después.
    nft("delete", "table", "inet", "bloqueador")
    resultado = nft("-f", "-", entrada=TABLA)
    if resultado.returncode != 0:
        print("nftables no aceptó la tabla:", resultado.stderr.strip())
        return False
    return True


def segundos_restantes(decision):
    """Devuelve los segundos que le quedan al bloqueo de una decisión."""
    aprobado = datetime.fromisoformat(decision["fecha"])
    pasados = (datetime.now(timezone.utc) - aprobado).total_seconds()
    # Se redondea hacia arriba, para que el bloqueo no dure menos.
    return math.ceil(decision["vence_en"] - pasados)


def aplicar(decision):
    """Bloquea la dirección de una decisión aprobada y todavía vigente."""
    if decision.get("estado") != "aprobado":
        return
    # La dirección se comprueba antes de entregarla a nftables.
    try:
        direccion = str(ipaddress.IPv4Address(decision["direccion"]))
        restantes = segundos_restantes(decision)
    except (KeyError, TypeError, ValueError):
        print("decisión con datos inválidos: no se aplica")
        return
    if restantes <= 0:
        return
    elemento = f"{{ {direccion} timeout {restantes}s }}"
    resultado = nft(
        "add", "element", "inet", "bloqueador", "bloqueados", elemento
    )
    if resultado.returncode != 0:
        print("nftables no aceptó el bloqueo:", resultado.stderr.strip())
        return
    print(
        f"bloqueada {direccion} hasta cumplir {decision['vence_en']} s "
        f"desde la decisión: quedan {restantes} s "
        f"(alerta {decision.get('alerta_id')}, "
        f"decidió {decision.get('decidido_por')})"
    )


def leer_decisiones():
    """Devuelve las decisiones del registro que están completas."""
    try:
        with open(RUTA_DECISIONES, encoding="utf-8") as archivo:
            lineas = archivo.readlines()
    except OSError:
        # El registro todavía no existe: no hay decisiones.
        return []
    decisiones = []
    for numero, linea in enumerate(lineas):
        try:
            decision = json.loads(linea)
        except ValueError:
            # La última línea puede estar a medio escribir: se lee en la
            # vuelta siguiente. Una línea dañada en otro lugar se salta.
            if numero == len(lineas) - 1:
                break
            decision = {}
        if not isinstance(decision, dict):
            decision = {}
        decisiones.append(decision)
    return decisiones


def seguir_registro():
    """Aplica las decisiones del registro a medida que se escriben."""
    aplicadas = 0
    while True:
        decisiones = leer_decisiones()
        for decision in decisiones[aplicadas:]:
            aplicar(decision)
        aplicadas = len(decisiones)
        time.sleep(1)


if __name__ == "__main__":
    if not preparar_tabla():
        sys.exit(1)
    print("bloqueador en marcha: tabla de nftables creada")
    seguir_registro()

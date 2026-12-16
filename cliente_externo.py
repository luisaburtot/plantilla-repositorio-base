"""Ejecuta la tabla de casos contra el servicio en marcha, por HTTP.

Usa un cliente HTTP real (httpx2), así que el servicio tiene que estar
arrancado. Primero comprueba /salud y después envía cada caso de casos.py,
imprime una línea por caso y el total.

Ejecutar desde la raíz del repositorio:
    python cliente_externo.py                         (puerto 8000)
    python cliente_externo.py http://127.0.0.1:8001   (otra dirección)
Termina con código 0 si todos los casos se cumplen y con 1 si alguno falla
o si no se puede conectar.
"""
import sys

import httpx2

from casos import CASOS, ejecutar_caso


def main(base_url):
    """Envía todos los casos; devuelve True si se cumplen todos."""
    # Health Check previo antes de ejecutar todos los casos
    with httpx2.Client(base_url=base_url, timeout=5) as chk:
        res = chk.get("/salud")
        if res.status_code != 200:
            print(f"El servicio respondió con estado {res.status_code} en /salud.")
            return False
    # Una línea por caso: veredicto, petición, estado esperado y obtenido.
    cumplidos = 0
    # Los casos que piden un análisis esperan la respuesta de Gemini.
    with httpx2.Client(base_url=base_url, timeout=60) as cliente:
        for caso in CASOS:
            ok, estado, _ = ejecutar_caso(cliente, caso)
            veredicto = "PASA " if ok else "FALLA"
            print(
                f"{veredicto} {caso['id']} {caso['metodo']} "
                f"{caso['ruta']} -> esperado {caso['estado']}, "
                f"obtenido {estado}"
            )
            cumplidos += 1 if ok else 0
    print(f"\n{cumplidos} de {len(CASOS)} casos cumplidos")
    return cumplidos == len(CASOS)


if __name__ == "__main__":
    # La dirección del servicio es el primer argumento, si se da.
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    try:
        resultado = main(base)
    except httpx2.ConnectError:
        # Servicio apagado o en otro puerto: un aviso, sin traza.
        sys.exit(f"No se pudo conectar a {base}. Arranca el servicio.")
    sys.exit(0 if resultado else 1)

"""Ejecuta los escenarios de extremo a extremo.

Uso:
    python ejecutar_escenarios.py [--destino interfaz|api]
                                  [--dos-veces]

Envía cada escenario a la solución levantada con Docker Compose y compara
la respuesta con lo esperado. Por omisión usa la interfaz, que es el camino
de una persona; con --destino api llama directo a la API. Con --dos-veces
repite la ejecución y comprueba que da los mismos resultados. Termina con
código 0 solo si todo se cumple.

El análisis de cada alerta lo hace el agente con Gemini, así que la solución
necesita su clave. La API consulta a Gemini una sola vez por alerta y guarda
el análisis: mientras siga en marcha, responde con el análisis guardado.
"""

import sys
import time
from urllib.parse import quote

import httpx2

from escenarios import ESCENARIOS

# Dirección de cada punto de entrada de la solución.
DESTINOS = {
    "interfaz": "http://127.0.0.1:8080",
    "api": "http://127.0.0.1:8000",
}

# Segundos que se espera cada respuesta. Un análisis incluye la consulta a
# Gemini, y la interfaz espera a la API hasta 60 segundos.
ESPERA = 90


def enviar(base, alerta_id, destino):
    """Hace la peticion por el camino que corresponda al destino."""
    # La interfaz recibe el identificador como parámetro de un GET.
    if destino == "interfaz":
        return httpx2.get(
            base + "/analizar",
            params={"alerta_id": alerta_id},
            timeout=ESPERA,
        )
    # La API lo recibe dentro de la ruta de un POST.
    ruta = "/alertas/" + quote(alerta_id, safe="") + "/analisis"
    return httpx2.post(base + ruta, timeout=ESPERA)


def evaluar(escenario, respuesta):
    """Devuelve los motivos por los que no se cumple (vacia: pasa)."""
    motivos = []
    if respuesta.status_code != escenario["estado"]:
        motivos.append(
            f"estado {respuesta.status_code}, "
            f"se esperaba {escenario['estado']}"
        )
    texto = respuesta.text
    for esperado in escenario["contiene"]:
        if esperado not in texto:
            motivos.append(f"falta {esperado!r}")
    for prohibido in escenario.get("no_contiene", []):
        if prohibido in texto:
            motivos.append(f"no debia aparecer {prohibido!r}")
    # Las fuentes se comparan solo en los escenarios que las declaran.
    if "fuentes" in escenario:
        try:
            fuentes = respuesta.json().get("fuentes")
        except ValueError:
            fuentes = None
        if fuentes != escenario["fuentes"]:
            motivos.append(
                f"fuentes {fuentes}, se esperaba {escenario['fuentes']}"
            )
    return motivos


def correr(destino="interfaz"):
    """Ejecuta todos los escenarios; devuelve un resultado por cada uno."""
    base = DESTINOS[destino]
    resultados = []
    for e in ESCENARIOS:
        inicio = time.perf_counter()
        try:
            respuesta = enviar(base, e["alerta"], destino)
            motivos = evaluar(e, respuesta)
            estado, cuerpo = respuesta.status_code, respuesta.text
        except httpx2.HTTPError as error:
            # Sin respuesta no se detiene: se anota el motivo y se sigue.
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado, cuerpo = 0, ""
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append(
            {
                "id": e["id"],
                "categoria": e["categoria"],
                "estado": estado,
                "ms": ms,
                "motivos": motivos,
                "cuerpo": cuerpo,
                "descripcion": e["descripcion"],
            }
        )
    return resultados


def imprimir(resultados):
    """Imprime una línea por escenario, sus motivos y el resumen."""
    for r in resultados:
        marca = "PASA " if not r["motivos"] else "FALLA"
        print(
            f"{marca} {r['id']} {r['categoria']:<16} {r['estado']:>3} "
            f"{r['ms']:>5} ms  {r['descripcion']}"
        )
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    print(
        f"\n{cumplidos} de {len(resultados)} escenarios cumplidos"
    )
    return cumplidos == len(resultados)


def firma(resultados):
    """Lo que debe repetirse igual en dos corridas: estado y motivos."""
    return [
        (r["id"], r["estado"], tuple(r["motivos"]))
        for r in resultados
    ]


if __name__ == "__main__":
    destino = "interfaz"
    if "--destino" in sys.argv:
        destino = sys.argv[sys.argv.index("--destino") + 1]
    primera = correr(destino)
    todo_bien = imprimir(primera)
    if "--dos-veces" in sys.argv:
        igual = firma(primera) == firma(correr(destino))
        print(
            "Segunda corrida: "
            + (
                "mismos resultados"
                if igual
                else "RESULTADOS DISTINTOS"
            )
        )
        todo_bien = todo_bien and igual
    sys.exit(0 if todo_bien else 1)

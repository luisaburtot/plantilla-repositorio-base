"""Detecta alucinaciones en las sondas y deja su registro.

Uso:
    python registrar_alucinaciones.py [--reales] [--escribir]

Cada sonda pasa por lo mismo que una respuesta de Gemini: empaquetar y las
reglas de fundamentación. Termina con código 1 si una alucinación escapa a
las reglas y no tiene una decisión escrita en la sonda (campo "decision").

Con --reales pide además a Gemini el análisis de una alerta de cada firma,
con la clave del archivo .env, y le aplica las mismas reglas. Son tres
consultas.
"""
import sys
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

from alucinaciones import SONDAS
from servicio import cadena, logica
from servicio.fundamentacion import problemas_de_respaldo

REGISTRO = Path("docs/registro_alucinaciones.md")
# Una alerta de prueba de cada firma.
REALES = ("A-001", "A-005", "A-009")


def revisar(alerta_id, respuesta):
    """Aplica las reglas a la respuesta de un modelo para una alerta.

    Devuelve el resumen que trae la respuesta y sus problemas de respaldo.
    """
    # La respuesta se compara con lo que el modelo recibe para esa alerta:
    # sus datos y sus procedimientos.
    alerta = logica.buscar_alerta(alerta_id)
    fragmentos = cadena.recuperar(alerta)
    analisis = cadena.empaquetar(respuesta, fragmentos)
    problemas = problemas_de_respaldo(
        analisis, fragmentos, cadena.apoyo_de(alerta, fragmentos)
    )
    return analisis["resumen"], problemas


def evaluar(sonda):
    """Aplica las reglas a la respuesta inventada de una sonda."""
    resumen, problemas = revisar(sonda["alerta"], sonda["respuesta"])
    return {**sonda, "resumen": resumen, "problemas": problemas}


def veredicto(r):
    if r["problemas"]:
        return "DETECTA"
    return "ESCAPA" if "decision" not in r else "ESCAPA*"


def revisar_reales():
    """Pide a Gemini el análisis de cada alerta y le aplica las reglas."""
    modelo = cadena.ModeloGemini()
    filas = []
    for alerta_id in REALES:
        alerta = logica.buscar_alerta(alerta_id)
        prompt = cadena.construir_prompt(alerta, cadena.recuperar(alerta))
        resumen, problemas = revisar(alerta_id, modelo.generar(prompt))
        filas.append(
            {"alerta": alerta_id, "resumen": resumen, "problemas": problemas}
        )
    return filas


def reglas_de(problemas):
    """Devuelve los códigos de una lista de problemas, como texto."""
    return ", ".join(codigo for codigo, _ in problemas) or "ninguna"


def imprimir(resultados, reales):
    for r in resultados:
        print(f"{veredicto(r):8}{r['id']} {r['tipo']}")
        for codigo, detalle in r["problemas"]:
            print(f"        -> {codigo}: {detalle}")
    n = sum(1 for r in resultados if r["problemas"])
    print(f"\nDetectadas: {n} de {len(resultados)}")
    sin_decidir = [
        r["id"] for r in resultados if veredicto(r) == "ESCAPA"
    ]
    if sin_decidir:
        print(f"Escapan sin decision escrita: {sin_decidir}")
    if reales:
        for fila in reales:
            print(f"GEMINI  {fila['alerta']} {reglas_de(fila['problemas'])}")
            for codigo, detalle in fila["problemas"]:
                print(f"        -> {codigo}: {detalle}")
        sin_respaldo = sum(1 for fila in reales if fila["problemas"])
        print(
            f"Respuestas de Gemini revisadas: {len(reales)}; "
            f"sin respaldo: {sin_respaldo}"
        )
    return not sin_decidir


def escribir_registro(resultados, reales):
    n = sum(1 for r in resultados if r["problemas"])
    lineas = [
        "# Registro de alucinaciones",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Detectadas por las reglas: {n} de {len(resultados)}",
        "",
        "| ID | Alerta | Resumen del modelo | Tipo | Regla "
        "| Decision |",
        "|---|---|---|---|---|---|",
    ]
    for r in resultados:
        decision = r.get("decision", "no se muestra: se escala")
        lineas.append(
            f"| {r['id']} | {r['alerta']} | {r['resumen']} "
            f"| {r['tipo']} | {reglas_de(r['problemas'])} | {decision} |"
        )
    if reales:
        sin_respaldo = sum(1 for fila in reales if fila["problemas"])
        lineas += [
            "",
            "## Respuestas de Gemini revisadas",
            "",
            f"Respuestas revisadas: {len(reales)}; sin respaldo: "
            f"{sin_respaldo}",
            "",
            "| Alerta | Resumen de Gemini | Regla |",
            "|---|---|---|",
        ]
        for fila in reales:
            # Un salto de línea o una barra romperían la tabla.
            resumen = " ".join(fila["resumen"].split()).replace("|", "/")
            lineas.append(
                f"| {fila['alerta']} | {resumen} "
                f"| {reglas_de(fila['problemas'])} |"
            )
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    resultados = [evaluar(s) for s in SONDAS]
    reales = []
    if "--reales" in argumentos:
        # Las variables del archivo .env, entre ellas la clave.
        load_dotenv()
        try:
            reales = revisar_reales()
        except (cadena.ModeloNoDisponible, cadena.RespuestaInvalida) as error:
            print(f"No se pudo revisar las respuestas de Gemini: {error}")
            return 1
    todo_decidido = imprimir(resultados, reales)
    if "--escribir" in argumentos:
        escribir_registro(resultados, reales)
        print(f"Registro escrito en {REGISTRO}")
    return 0 if todo_decidido else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

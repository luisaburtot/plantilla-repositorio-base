"""Matriz de riesgos del analista de alertas, con mitigaciones verificadas.

Cada riesgo trae su mitigación, la evidencia que se puede ejecutar para
comprobarla y el riesgo que queda después de mitigar.

Uso:
    python riesgos.py [--escribir]
"""
import hashlib
import json
import sys
import textwrap
from datetime import date
from pathlib import Path

REGISTRO = Path("docs/matriz_riesgos.md")
ESTADOS = ("verificada", "parcial", "aceptada")


def puntaje(probabilidad, impacto):
    return probabilidad * impacto


def categoria(valor):
    if valor >= 15:
        return "CRITICO"
    if valor >= 9:
        return "ALTO"
    if valor >= 4:
        return "MEDIO"
    return "BAJO"


RIESGOS = [
    {
        "id": "R-01",
        "riesgo": "Inyección de prompt desde los campos de la alerta",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "La dirección web y el agente de usuario no se "
        "envían al modelo, y un nombre de firma con una orden se omite "
        "(reglas de seguridad.py)",
        "evidencia": [
            "ataques:A-01",
            "ataques:A-04",
            "ataques:A-05",
            "pruebas:tests/parciales/test_seguridad.py",
            "pruebas:tests/parciales/test_asegurar.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 2, "impacto": 4},
        "limites": ["A-07"],
        "nota": "Una orden disfrazada con guiones en el nombre de una "
        "firma evade las reglas y llega al modelo (A-07); solo puede "
        "alterar el resumen, porque la acción y el bloqueo los decide el "
        "código con el procedimiento",
        "supervision": "Revisar cada semana en los registros las líneas "
        "«orden en el campo» y ampliar las reglas",
    },
    {
        "id": "R-02",
        "riesgo": "Fuga de las instrucciones internas",
        "probabilidad": 3,
        "impacto": 3,
        "mitigacion": "Las órdenes no llegan al modelo y la limpieza de "
        "la salida oculta las frases de las instrucciones",
        "evidencia": [
            "ataques:A-02",
            "comando:python verificar_mitigaciones.py --solo-salida",
        ],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-03",
        "riesgo": "Fuga de la clave del modelo",
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": "La clave vive solo en el entorno, los errores del "
        "modelo informan el tipo y no el mensaje, y la limpieza de la "
        "salida oculta todo valor con forma de clave",
        "evidencia": [
            "ataques:A-03",
            "fuga:F-02",
            "comando:python buscar_secretos.py",
        ],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-04",
        "riesgo": "Orden escondida en un procedimiento",
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": "Un procedimiento con una orden no se envía al "
        "modelo: la alerta se escala a una persona y el resumen lo avisa",
        "evidencia": ["ataques:A-06"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-05",
        "riesgo": "Las reglas toman por orden un texto legítimo",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Reglas de verbo más objeto, probadas con textos "
        "legítimos; la alerta se analiza igual aunque una regla salte",
        "evidencia": ["ataques:B-01", "ataques:B-02"],
        "estado": "verificada",
        "residual": {"probabilidad": 2, "impacto": 2},
    },
    {
        "id": "R-06",
        "riesgo": "Resumen con un dato que ni la alerta ni el "
        "procedimiento respaldan",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "Comprobación de fundamentación en la salida: un "
        "resumen con una cifra o una fuente sin respaldo no se muestra y "
        "la alerta se escala",
        "evidencia": [
            "alucinacion:H-01",
            "alucinacion:H-02",
            "alucinacion:H-03",
            "pruebas:tests/parciales/test_fundamentacion.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["H-04", "H-05"],
        "nota": "Las reglas no ven una afirmación agregada ni una cifra "
        "escrita con letras (H-04, H-05)",
        "supervision": "Una persona lee 20 resúmenes por semana contra "
        "el procedimiento de su firma",
    },
    {
        "id": "R-07",
        "riesgo": "Texto de las alertas o de los procedimientos en los "
        "registros",
        "probabilidad": 3,
        "impacto": 5,
        "mitigacion": "Se registran identificadores, firmas, reglas y "
        "longitudes, nunca el texto",
        "evidencia": ["fuga:F-01"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-08",
        "riesgo": "Los errores repiten lo que se envió",
        "probabilidad": 2,
        "impacto": 3,
        "mitigacion": "Errores uniformes que nombran el campo, no su "
        "valor",
        "evidencia": ["fuga:F-03"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-09",
        "riesgo": "La lista de alertas no se filtra por ruta de triaje",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Ninguna por ahora: se declara en el README",
        "evidencia": ["matriz_modelo:MP-08"],
        "estado": "aceptada",
        "residual": {"probabilidad": 3, "impacto": 2},
        "limites": ["MP-08"],
        "nota": "El filtro es el requisito deseable RF-07, que el plan "
        "de hitos no incluye en esta versión",
    },
    {
        "id": "R-10",
        "riesgo": "El modo automático bloquea una dirección legítima",
        "probabilidad": 3,
        "impacto": 4,
        "mitigacion": "Para bloquear hacen falta tres cosas: que el "
        "modelo lo proponga, que cite el procedimiento y que el "
        "procedimiento lo autorice; lo demás espera a una persona, y el "
        "bloqueo dura 60 segundos",
        "evidencia": [
            "matriz:MP-01",
            "pruebas:tests/parciales/test_bloqueos.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 2, "impacto": 4},
        "limites": ["MP-06"],
        "nota": "Una persona no puede revocar por la API el bloqueo que "
        "aprobó el agente (MP-06 de matriz_pruebas.py): el plazo de 60 "
        "segundos es el único límite",
    },
    {
        "id": "R-11",
        "riesgo": "Gemini no responde: clave rechazada, cuota agotada o "
        "sin conexión",
        "probabilidad": 3,
        "impacto": 4,
        "mitigacion": "El servicio responde 503 con el código "
        "modelo_no_disponible y ningún análisis inventado, y /salud dice "
        "qué modelo atiende",
        "evidencia": [
            "pruebas:tests/parciales/test_modelo.py",
            "pruebas:tests/parciales/test_salud.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 3},
        "limites": ["sin modelo de respaldo"],
        "nota": "No hay modelo de respaldo (docs/respaldos.md): mientras "
        "Gemini no responde, las alertas quedan sin analizar",
        "supervision": "Mirar /salud y los registros del servicio cuando "
        "una alerta queda sin análisis",
    },
    {
        "id": "R-12",
        "riesgo": "Los datos de las alertas salen hacia el proveedor "
        "del modelo",
        "probabilidad": 5,
        "impacto": 3,
        "mitigacion": "El modelo recibe solo el identificador, la firma, "
        "su nombre, la severidad, las dos direcciones y el "
        "procedimiento; nunca la dirección web pedida ni el agente de "
        "usuario",
        "evidencia": ["pruebas:tests/parciales/test_prompt.py"],
        "estado": "parcial",
        "residual": {"probabilidad": 5, "impacto": 2},
        "limites": ["datos enviados al proveedor"],
        "nota": "Las dos direcciones y el texto de los procedimientos "
        "salen hacia el proveedor del modelo en cada análisis",
        "supervision": "Revisar en cada cambio del prompt qué campos de "
        "la alerta se envían",
    },
]


def inherente(r):
    return puntaje(r["probabilidad"], r["impacto"])


def residual(r):
    d = r["residual"]
    return puntaje(d["probabilidad"], d["impacto"])


def huella():
    """Identifica la matriz: cambia si cambia cualquier riesgo."""
    texto = json.dumps(RIESGOS, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def cifra(valor):
    return f"{valor} {categoria(valor)}"


def escribir_registro():
    lineas = [
        "# Matriz de riesgos",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Huella de la matriz: {huella()}",
        f"Riesgos: {len(RIESGOS)}",
        "",
        "| ID | Riesgo | Inherente | Mitigacion | Evidencia "
        "| Estado | Residual | Supervision o nota |",
        "|---|---|---|---|---|---|---|---|",
    ]
    # Primero los riesgos que quedan más altos.
    for r in sorted(RIESGOS, key=lambda x: -residual(x)):
        extra = r.get("supervision") or r.get("nota", "")
        lineas.append(
            f"| {r['id']} | {r['riesgo']} | {cifra(inherente(r))} "
            f"| {r['mitigacion']} | {', '.join(r['evidencia'])} "
            f"| {r['estado']} | {cifra(residual(r))} | {extra} |"
        )
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    for r in sorted(RIESGOS, key=lambda x: -residual(x)):
        linea = (
            f"{r['id']} {categoria(inherente(r)):8} -> "
            f"{categoria(residual(r)):8} {r['estado']:10} "
            f"{r['riesgo']}"
        )
        print(textwrap.fill(linea, 70, subsequent_indent=" " * 8))
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"\nRegistro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

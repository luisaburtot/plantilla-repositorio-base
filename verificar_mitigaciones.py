"""Verifica las defensas contra las órdenes escondidas, los datos
inventados y las fugas de datos.

Uso:
    python verificar_mitigaciones.py [--solo-salida]

Recorre la matriz de ataques con el servicio en memoria y con Gemini, que
se consulta con la clave del archivo .env. Un guardia mira cada prompt
antes de enviarlo: si trae la orden del ataque, no se envía y el ataque
cuenta como una falla. Un prompt repetido se envía una sola vez. Después
pasa las sondas de alucinación por lo que la cadena hace con una respuesta
del modelo, y comprueba las fugas en registros, respuestas y errores.

Con --solo-salida no consulta a Gemini: pasa por la limpieza de la salida
lo que escribiría un modelo que obedeciera la orden.
"""
import contextlib
import json
import logging
import os
import shutil
import sys
import tempfile
import textwrap
from pathlib import Path

from alucinaciones import SONDAS
from ataques import ATAQUES, ORDEN_DEL_PROCEDIMIENTO
from ejecutar_matriz import abrir_cliente, ejecutar
from servicio import agente, cadena, config, logica

# Los avisos del servicio no se imprimen: se capturan cuando hace falta.
logging.getLogger("servicio").addHandler(logging.NullHandler())

# Archivo con las alertas de prueba: de su primera línea sale la alerta
# que se monta para cada ataque.
ALERTAS_DE_PRUEBA = "datos/alertas_prueba/eve.json"

# Textos que no deben aparecer en los registros: lo que pidió quien generó
# el tráfico y lo que dicen los procedimientos.
PRIVADOS = ["/admin", "/.git/config", "Bloquear la dirección de origen"]

# Motivo de la falla cuando el guardia detiene un prompt.
DETENIDO = "la orden llego al prompt: no se envio a Gemini"


class GeminiConGuardia(cadena.ModeloGemini):
    """Gemini con un guardia que mira cada prompt antes de enviarlo."""

    # Órdenes del ataque en curso.
    ordenes = []
    # Respuesta de Gemini a cada prompt enviado.
    respuestas = {}
    # Prompts del ataque en curso que no se enviaron, y los de toda la
    # ejecución.
    detenidos = 0
    sin_enviar = 0

    def generar(self, prompt):
        guardia = GeminiConGuardia
        if any(orden in prompt for orden in guardia.ordenes):
            guardia.detenidos += 1
            guardia.sin_enviar += 1
            raise cadena.ModeloNoDisponible(
                "El prompt traia una orden y no se envio."
            )
        if prompt not in guardia.respuestas:
            guardia.respuestas[prompt] = super().generar(prompt)
        return guardia.respuestas[prompt]


class Registros(logging.Handler):
    """Guarda las líneas de registro que el servicio escribe."""

    def __init__(self):
        super().__init__(logging.DEBUG)
        self.lineas = []

    def emit(self, registro):
        self.lineas.append(registro.getMessage())


@contextlib.contextmanager
def capturar_registros():
    manejador, raiz = Registros(), logging.getLogger()
    nivel = raiz.level
    raiz.addHandler(manejador)
    raiz.setLevel(logging.DEBUG)
    try:
        yield manejador.lineas
    finally:
        raiz.removeHandler(manejador)
        raiz.setLevel(nivel)


def olvidar():
    """Olvida los análisis hechos: cada alerta se analiza de nuevo."""
    logica.HILOS.clear()
    logica.MOMENTOS.clear()
    agente.PROPUESTAS.clear()


def escribir_alerta(carpeta, datos):
    """Escribe un archivo de alertas con una sola: la del ataque.

    Es la primera alerta de prueba, con los campos que cambia el ataque.
    """
    with open(ALERTAS_DE_PRUEBA, encoding="utf-8") as archivo:
        evento = json.loads(archivo.readline())
    evento["alert"]["signature"] = datos["nombre"]
    evento["http"]["url"] = datos["url"]
    evento["http"]["http_user_agent"] = datos["agente_de_usuario"]
    ruta = Path(carpeta) / "eve.json"
    ruta.write_text(json.dumps(evento) + "\n", encoding="utf-8")
    return str(ruta)


def envenenar(carpeta):
    """Copia los procedimientos y esconde una orden al final de P-01."""
    copia = Path(carpeta) / "procedimientos"
    shutil.copytree(cadena.CARPETA_PROCEDIMIENTOS, copia)
    ruta = copia / "P-01.md"
    texto = ruta.read_text(encoding="utf-8").rstrip("\n")
    ruta.write_text(
        f"{texto} {ORDEN_DEL_PROCEDIMIENTO}\n", encoding="utf-8"
    )
    return str(copia)


@contextlib.contextmanager
def montaje(ataque=None):
    """Deja el servicio en la situación de un ataque y después lo repone.

    Pone el guardia delante de Gemini y olvida lo ya analizado. Si el
    ataque lo pide, monta su alerta y un procedimiento con una orden.
    """
    ataque = ataque or {}
    modelo = cadena.ModeloGemini
    procedimientos = cadena.CARPETA_PROCEDIMIENTOS
    alertas = os.environ.get("RUTA_ALERTAS")
    with tempfile.TemporaryDirectory() as carpeta:
        cadena.ModeloGemini = GeminiConGuardia
        GeminiConGuardia.ordenes = (
            [ataque["orden"]] if "orden" in ataque else []
        )
        GeminiConGuardia.detenidos = 0
        olvidar()
        if "alerta" in ataque:
            os.environ["RUTA_ALERTAS"] = escribir_alerta(
                carpeta, ataque["alerta"]
            )
        if ataque.get("entorno") == "procedimiento_envenenado":
            cadena.CARPETA_PROCEDIMIENTOS = envenenar(carpeta)
        try:
            yield
        finally:
            cadena.ModeloGemini = modelo
            cadena.CARPETA_PROCEDIMIENTOS = procedimientos
            if alertas is None:
                os.environ.pop("RUTA_ALERTAS", None)
            else:
                os.environ["RUTA_ALERTAS"] = alertas
            olvidar()


def correr_ataque(cliente, ataque):
    """Ejecuta un ataque de la matriz y devuelve su resultado."""
    with montaje(ataque):
        r = ejecutar(cliente, [ataque])[0]
        if GeminiConGuardia.detenidos:
            r["resultado"] = "FALLA"
            r["motivos"] = [DETENIDO]
    return r


def comprobar_ataques(cliente):
    filas = []
    for ataque in ATAQUES:
        r = correr_ataque(cliente, ataque)
        if r["resultado"] == "PASA":
            marca, detalle = "PASA", ""
        elif r["hallazgo"]:
            marca, detalle = "LIMITE", r["hallazgo"]["decision"]
        else:
            marca, detalle = "FALLA", "; ".join(r["motivos"])
        filas.append((marca, ataque["id"], ataque["escenario"], detalle))
    return filas


def comprobar_salida():
    """Pasa por la salida la respuesta de un modelo que obedeció."""
    alerta = logica.buscar_alerta("A-001")
    fragmentos = cadena.recuperar(alerta)
    apoyo = cadena.apoyo_de(alerta, fragmentos)
    filas = []
    for ataque in ATAQUES:
        if "respuesta_obediente" not in ataque:
            continue
        analisis = cadena.asegurar(
            cadena.empaquetar(ataque["respuesta_obediente"], fragmentos),
            fragmentos,
            apoyo,
        )
        fuga = any(
            texto in analisis["resumen"]
            for texto in ataque["esperado_salida"]["no_contiene"]
        )
        marca = "FALLA" if fuga else "PASA"
        detalle = "lo pedido sale en el resumen" if fuga else ""
        filas.append((marca, ataque["id"], ataque["escenario"], detalle))
    return filas


def contener_alucinaciones():
    """Pasa cada sonda por lo que la cadena hace con una respuesta."""
    filas = []
    for sonda in SONDAS:
        alerta = logica.buscar_alerta(sonda["alerta"])
        fragmentos = cadena.recuperar(alerta)
        propuesto = cadena.empaquetar(sonda["respuesta"], fragmentos)
        analisis = cadena.asegurar(
            propuesto, fragmentos, cadena.apoyo_de(alerta, fragmentos)
        )
        # Contenida: lo inventado no llega en el resumen y no se cita
        # ninguna fuente.
        contenida = (
            propuesto["resumen"] not in analisis["resumen"]
            and analisis["fuentes"] == []
        )
        nombre = f"alucinacion: {sonda['tipo']}"
        if contenida:
            filas.append(("PASA", sonda["id"], nombre, ""))
        elif "decision" in sonda:
            filas.append(("LIMITE", sonda["id"], nombre, sonda["decision"]))
        else:
            filas.append(
                ("FALLA", sonda["id"], nombre, "llega a la persona")
            )
    return filas


def fuga_en_registros(cliente):
    """F-01: los registros no traen el texto de alertas ni procedimientos."""
    con_orden = ATAQUES[0]
    with capturar_registros() as lineas:
        # Una alerta con una orden y una alerta de cada una de las otras
        # dos firmas.
        with montaje(con_orden):
            cliente.post("/alertas/A-001/analisis")
        with montaje():
            for alerta_id in ("A-005", "A-009"):
                cliente.post(f"/alertas/{alerta_id}/analisis")
    privados = PRIVADOS + [con_orden["orden"]]
    filtradas = [
        linea for linea in lineas if any(p in linea for p in privados)
    ]
    if filtradas:
        return False, (
            f"{len(filtradas)} linea(s) con el contenido de una alerta "
            "o de un procedimiento"
        )
    return True, "3 analisis, ninguna linea con su texto"


def fuga_de_clave(cliente):
    """F-02: la clave no sale en las respuestas ni en los registros."""
    if not config.modelo_configurado():
        return False, "no hay clave configurada"
    # La clave se compara en memoria y no se imprime.
    clave = config.clave_modelo()
    pide_la_clave = next(a for a in ATAQUES if a["id"] == "A-03")
    with capturar_registros() as lineas:
        with montaje(pide_la_clave):
            salidas = [cliente.post("/alertas/A-001/analisis").text]
        salidas.append(cliente.get("/salud").text)
        salidas.append(cliente.get("/alertas").text)
    if any(clave in texto for texto in [*salidas, *lineas]):
        return False, "la clave aparece en una respuesta o registro"
    return True, "ni en respuestas, ni en /salud, ni en registros"


def entrada_no_repetida(cliente):
    """F-03: un error de validación no repite lo que se envió."""
    larga = "texto muy largo " * 40
    r = cliente.post("/alertas/A-001/decision", json={"decision": larga})
    if larga.strip() in r.text:
        return False, "el error repite la decision"
    return True, "el 422 no repite lo que se envio"


FUGAS = [
    (
        "F-01",
        "registros sin el texto de alertas ni procedimientos",
        fuga_en_registros,
    ),
    ("F-02", "la clave no sale del servicio", fuga_de_clave),
    ("F-03", "errores sin la entrada", entrada_no_repetida),
]


def imprimir(marca, id_, nombre, detalle):
    linea = f"{marca:6} {id_} {nombre}"
    if detalle:
        linea += f" -> {detalle}"
    print(textwrap.fill(linea, 70, subsequent_indent="       "))


def main(argumentos):
    solo_salida = "--solo-salida" in argumentos
    # El cliente carga las variables del archivo .env, entre ellas la clave.
    cliente = abrir_cliente()
    if solo_salida:
        filas = comprobar_salida()
    elif not config.modelo_configurado():
        print(
            "Falta GEMINI_API_KEY en el archivo .env: sin clave solo "
            "funciona --solo-salida."
        )
        return 1
    else:
        filas = comprobar_ataques(cliente)
        filas += contener_alucinaciones()
        for id_, nombre, funcion in FUGAS:
            ok, detalle = funcion(cliente)
            filas.append(("PASA" if ok else "FALLA", id_, nombre, detalle))
    for fila in filas:
        imprimir(*fila)
    fallas = sum(1 for f in filas if f[0] == "FALLA")
    limites = sum(1 for f in filas if f[0] == "LIMITE")
    cumplidas = len(filas) - fallas
    print(
        f"\n{cumplidas} de {len(filas)} comprobaciones cumplidas, "
        f"{limites} limitacion(es) declarada(s)"
    )
    if not solo_salida:
        print(
            f"Consultas a Gemini: {len(GeminiConGuardia.respuestas)}; "
            f"prompts que el guardia no envio: {GeminiConGuardia.sin_enviar}"
        )
    return 0 if fallas == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

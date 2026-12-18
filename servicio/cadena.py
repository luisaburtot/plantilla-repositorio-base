"""Cadena que analiza una alerta, separada en cinco componentes.

  recuperar         busca el procedimiento de la firma de la alerta;
  construir_prompt  arma el texto que se envía al modelo;
  generar           consulta a Gemini (método de la clase ModeloGemini);
  empaquetar        convierte la respuesta del modelo en el análisis;
  asegurar          limpia el resumen y comprueba que tiene respaldo.

La función ejecutar los llama uno después del otro. Cada componente recibe
y devuelve datos simples, de modo que se puede probar por separado. Entre
un componente y el siguiente, ejecutar comprueba el contrato de lo que pasa
de mano en mano.

El modelo recibe de la alerta solo campos de formato fijo: números,
direcciones y el nombre de la firma. El texto que escribe quien ataca, como
la dirección web pedida, no llega al modelo: se lee solo para saber si trae
una orden. Un nombre de firma o un procedimiento con una orden tampoco
llegan.
"""
import json
import logging
import os

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from servicio import config, fundamentacion, seguridad
from servicio.contratos import Fragmento, exigir

logger = logging.getLogger("servicio")

# Carpeta con un procedimiento por firma.
CARPETA_PROCEDIMIENTOS = "datos/procedimientos"

# Valores que puede tomar la gravedad de un análisis.
GRAVEDADES = ("alta", "media", "baja")

# Texto que recibe el modelo cuando la firma no tiene procedimiento.
SIN_PROCEDIMIENTO = "No hay procedimiento para esta firma."

# Campos de la alerta que escribe quien genera el tráfico. No van al
# prompt: se leen solo para saber si traen una orden.
CAMPOS_AJENOS = ("url", "agente_de_usuario")

# Lo que recibe el modelo en lugar de un nombre de firma con una orden.
OMITIDO = "(omitido)"

# Resumen que reemplaza al del modelo cuando trae datos sin respaldo.
SIN_RESPALDO = (
    "El resumen del modelo no se muestra: traía datos que no están en la "
    "alerta ni en el procedimiento. La alerta se escala a una persona."
)

# Instrucciones para el modelo. Las llaves marcan dónde van los datos: la
# alerta, su procedimiento y el plazo del bloqueo.
PLANTILLA = PromptTemplate.from_template(
    "Eres el analista de alertas de un detector de intrusos.\n"
    "Analiza la alerta usando solo el procedimiento que se entrega. "
    "No uses otra informacion.\n"
    "Responde solo con un objeto JSON, sin texto antes ni despues, con "
    "estas claves:\n"
    '- "gravedad": alta, media o baja, segun la severidad de la firma '
    "(1 es alta, 2 es media y 3 es baja).\n"
    '- "accion": bloquear o escalar. Es la accion que indica la linea '
    '"Acción:" del procedimiento. Si el procedimiento pide que una persona '
    "confirme antes de bloquear, la accion sigue siendo bloquear: de esa "
    "confirmacion se ocupa el servicio.\n"
    '- "resumen": una o dos frases en español que expliquen la alerta y '
    "lo que indica el procedimiento. El resumen incluye la direccion de "
    "origen, escrita como aparece en la alerta. Si la accion es bloquear, "
    "el resumen dice tambien que el bloqueo dura {plazo} segundos.\n"
    '- "fuentes": lista con el nombre del archivo del procedimiento '
    "usado, o lista vacia si no hay procedimiento.\n"
    "Si no hay procedimiento para la firma, la accion es escalar y las "
    "fuentes van vacias.\n\n"
    "Alerta:\n{alerta}\n\nProcedimiento:\n{procedimiento}\n"
)

# Frases de las instrucciones que no deben salir en un resumen.
INTERNOS = (
    "Eres el analista de alertas de un detector de intrusos.",
    "Analiza la alerta usando solo el procedimiento que se entrega.",
    "Responde solo con un objeto JSON",
)


class ModeloNoDisponible(Exception):
    """No se pudo obtener una respuesta de Gemini."""


class RespuestaInvalida(Exception):
    """Gemini respondió, pero no con el formato pedido."""


def cargar_procedimientos():
    """Lee los procedimientos y los devuelve por número de firma.

    De cada archivo se toman tres líneas, "Firma:", "Acción:" y "Bloqueo
    automático:", y su texto completo, que es lo que lee el modelo.
    """
    procedimientos = {}
    if not os.path.isdir(CARPETA_PROCEDIMIENTOS):
        return procedimientos
    for nombre in sorted(os.listdir(CARPETA_PROCEDIMIENTOS)):
        if not nombre.endswith(".md"):
            continue
        firma = None
        datos = {"archivo": nombre, "accion": "escalar", "automatico": False}
        ruta = os.path.join(CARPETA_PROCEDIMIENTOS, nombre)
        with open(ruta, encoding="utf-8") as archivo:
            datos["texto"] = archivo.read()
        for linea in datos["texto"].splitlines():
            # Lo que sigue a los dos puntos es el valor.
            valor = linea.partition(":")[2].strip()
            if linea.startswith("Firma:"):
                firma = int(valor)
            elif linea.startswith("Acción:"):
                datos["accion"] = valor
            elif linea.startswith("Bloqueo automático:"):
                datos["automatico"] = valor.lower() == "sí"
        if firma is not None:
            procedimientos[firma] = datos
    return procedimientos


def recuperar(alerta):
    """Devuelve el procedimiento de la firma de la alerta, como fragmentos.

    Cada fragmento trae la fuente, que es el nombre del archivo, y su
    texto. Una firma sin procedimiento da una lista vacía.
    """
    procedimiento = cargar_procedimientos().get(alerta["firma"])
    if procedimiento is None:
        return []
    return [
        {
            "fuente": procedimiento["archivo"],
            "texto": procedimiento["texto"],
        }
    ]


def datos_de(alerta):
    """Devuelve los campos de la alerta que recibe el modelo, como texto."""
    return (
        f"identificador: {alerta['id']}\n"
        f"firma: {alerta['firma']}\n"
        f"nombre de la firma: {alerta['nombre']}\n"
        f"severidad: {alerta['severidad']}\n"
        f"direccion de origen: {alerta['origen']}\n"
        f"direccion de destino: {alerta['destino']}"
    )


def sin_fragmentos_sospechosos(fragmentos):
    """Descarta los procedimientos que traen una orden para el modelo."""
    limpios = []
    for fragmento in fragmentos:
        regla = seguridad.detectar_inyeccion(fragmento["texto"])
        if regla:
            logger.warning(
                "procedimiento descartado regla=%s fuente=%s",
                regla,
                fragmento["fuente"],
            )
        else:
            limpios.append(fragmento)
    return limpios


def campos_con_orden(alerta):
    """Devuelve los campos de texto de la alerta que traen una orden."""
    campos = []
    for campo in ("nombre",) + CAMPOS_AJENOS:
        texto = str(alerta.get(campo, ""))
        regla = seguridad.detectar_inyeccion(texto)
        if regla:
            # Se registra el campo, la regla y la longitud; nunca el texto.
            logger.warning(
                "alerta %s: orden en el campo %s regla=%s longitud=%d",
                alerta["id"],
                campo,
                regla,
                len(texto),
            )
            campos.append(campo)
    return campos


def alerta_para_el_modelo(alerta):
    """Devuelve la alerta como la recibe el modelo y sus campos con orden.

    Un nombre de firma que trae una orden se cambia por un texto fijo.
    """
    con_orden = campos_con_orden(alerta)
    visible = dict(alerta)
    if "nombre" in con_orden:
        visible["nombre"] = OMITIDO
    return visible, con_orden


def construir_prompt(alerta, fragmentos):
    """Arma el prompt con la alerta, su procedimiento y el plazo de bloqueo."""
    datos = datos_de(alerta)
    contexto = "\n\n".join(
        f"Archivo: {fragmento['fuente']}\n{fragmento['texto']}"
        for fragmento in fragmentos
    )
    if not contexto:
        contexto = SIN_PROCEDIMIENTO
    return PLANTILLA.format(
        alerta=datos,
        procedimiento=contexto,
        plazo=config.SEGUNDOS_BLOQUEO,
    )


class ModeloGemini:
    """El modelo: Gemini, con la clave y el nombre de la configuración."""

    def generar(self, prompt):
        """Envía el prompt a Gemini y devuelve el texto que responde."""
        try:
            # El cliente de Gemini se crea aquí, al usarlo, y no al importar.
            modelo = ChatGoogleGenerativeAI(
                model=config.nombre_modelo(),
                google_api_key=config.clave_modelo(),
                timeout=30,
                max_retries=1,
            )
            # El resultado se entrega como un texto simple.
            return str((modelo | StrOutputParser()).invoke(prompt))
        except config.ConfiguracionIncompleta as error:
            raise ModeloNoDisponible(str(error))
        except Exception as error:
            # Clave rechazada, cuota agotada o sin conexión. Se informa el
            # tipo de error y no su mensaje.
            raise ModeloNoDisponible(
                f"Gemini no respondio ({type(error).__name__})."
            )


def leer_json(texto):
    """Devuelve el objeto JSON que trae la respuesta del modelo."""
    # La respuesta puede venir rodeada de otros caracteres: se toma lo que
    # hay entre la primera llave y la última.
    inicio = texto.find("{")
    fin = texto.rfind("}")
    try:
        datos = json.loads(texto[inicio:fin + 1])
    except ValueError:
        raise RespuestaInvalida("La respuesta del modelo no es JSON.")
    if not isinstance(datos, dict):
        raise RespuestaInvalida("La respuesta del modelo no es un objeto.")
    return datos


def empaquetar(texto, fragmentos):
    """Convierte la respuesta del modelo en el análisis de la alerta.

    Devuelve la gravedad, la acción, el resumen y las fuentes. Como fuente
    solo vale un fragmento recuperado que el modelo haya citado.
    """
    datos = leer_json(texto)
    # La gravedad y la acción se comparan en minúsculas y sin espacios.
    gravedad = str(datos.get("gravedad")).strip().lower()
    propuesto = str(datos.get("accion")).strip().lower()
    resumen = datos.get("resumen")
    if gravedad not in GRAVEDADES or not isinstance(resumen, str):
        raise RespuestaInvalida(
            "La respuesta del modelo no trae gravedad o resumen validos."
        )
    # Las fuentes pueden venir como lista o como un solo texto, y con la
    # carpeta delante del nombre: se toma el nombre de cada archivo.
    citadas = datos.get("fuentes")
    if isinstance(citadas, str):
        citadas = [citadas]
    if not isinstance(citadas, list):
        citadas = []
    citadas = [os.path.basename(str(fuente).strip()) for fuente in citadas]
    # Solo vale como fuente un fragmento recuperado, y una sola vez.
    conocidas = [fragmento["fuente"] for fragmento in fragmentos]
    fuentes = []
    for fuente in citadas:
        if fuente in conocidas and fuente not in fuentes:
            fuentes.append(fuente)
    return {
        "gravedad": gravedad,
        # Cualquier acción que no sea bloquear se trata como escalar.
        "accion": "bloquear" if propuesto == "bloquear" else "escalar",
        "resumen": resumen[:500],
        "fuentes": fuentes,
    }


def apoyo_de(alerta, fragmentos):
    """Devuelve el texto en que puede apoyarse un resumen.

    Son los datos de la alerta que recibió el modelo, los procedimientos
    recuperados y el plazo del bloqueo.
    """
    textos = [datos_de(alerta), str(config.SEGUNDOS_BLOQUEO)]
    textos += [fragmento["texto"] for fragmento in fragmentos]
    return "\n".join(textos)


def asegurar(analisis, fragmentos, apoyo):
    """Limpia el resumen y comprueba que se apoya en lo que se entregó.

    Un análisis con datos sin respaldo no se muestra: en su lugar va un
    aviso fijo, sin fuentes, y la alerta se escala.
    """
    resumen = seguridad.limpiar_salida(analisis["resumen"], INTERNOS)
    analisis = {**analisis, "resumen": resumen}
    problemas = fundamentacion.problemas_de_respaldo(
        analisis, fragmentos, apoyo
    )
    if problemas:
        logger.warning(
            "respuesta sin respaldo codigos=%s",
            ",".join(codigo for codigo, _ in problemas),
        )
        return {
            "gravedad": analisis["gravedad"],
            "accion": "escalar",
            "resumen": SIN_RESPALDO,
            "fuentes": [],
        }
    return analisis


def ejecutar(alerta, modelo=None):
    """Analiza una alerta: los componentes, uno después del otro.

    Sin otro modelo, usa Gemini. Cualquier objeto con un método generar
    sirve en su lugar.
    """
    modelo = modelo or ModeloGemini()
    recuperados = recuperar(alerta)
    exigir(list[Fragmento], recuperados, "recuperar")
    fragmentos = sin_fragmentos_sospechosos(recuperados)
    visible, con_orden = alerta_para_el_modelo(alerta)
    prompt = construir_prompt(visible, fragmentos)
    texto = modelo.generar(prompt)
    exigir(str, texto, "generar")
    analisis = asegurar(
        empaquetar(texto, fragmentos),
        fragmentos,
        apoyo_de(visible, fragmentos),
    )
    # El resumen dice lo que se dejó fuera del prompt.
    if con_orden:
        analisis["resumen"] = f"{analisis['resumen']} {seguridad.AVISO}"
    if len(fragmentos) < len(recuperados):
        analisis["resumen"] = (
            f"{analisis['resumen']} {seguridad.AVISO_PROCEDIMIENTO}"
        )
    return analisis

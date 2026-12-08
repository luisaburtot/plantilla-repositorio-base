"""Servicio RAG completo: indexar, recuperar, filtrar, citar, generar y registrar.

Une en un solo flujo las piezas del repositorio:
  - indexar_corpus.py    -> abre el índice persistido y lo completa de forma
                            incremental (solo agrega los ids que faltan).
  - recuperacion.py      -> formatear_contexto (contexto numerado [1], [2]...
                            y mapa número -> fuente).
  - registro_prompts.py  -> versiones registradas del prompt, con huella y diff.
  - logging_rag.py       -> JsonFormatter, trace_id_var y detectar_inyeccion.
  - registro_rag.py      -> medir(): tiempo por etapa.
  - grafo_supervision.py -> punto de supervisión humana con interrupt()/Command.

Modos de uso (desde la raíz del proyecto, con el entorno virtual activo):
    python servicio_rag.py
        Corrida de punta a punta con una pregunta de ejemplo: muestra los logs
        JSON, la respuesta completa del servicio y el punto de supervisión
        humana, y termina con "Proceso terminado sin errores.".
    python servicio_rag.py "tu pregunta"
        La misma corrida de punta a punta, con tu pregunta.
    python servicio_rag.py --consola
        Consola interactiva: escribes preguntas y recibes la respuesta con sus
        fuentes; los logs quedan solo en el archivo. Acepta comandos (/ayuda).

Cada consulta devuelve un diccionario con:
  respuesta  texto final, siempre con la línea "Fuentes: ..." al final
  fuentes    lista de archivos del corpus que respaldan la respuesta
  trace_id   identificador que comparten todos los logs de esa consulta
  auditoria  la lista de eventos registrados (solo longitudes y conteos)

Los logs se escriben en logs/servicio_rag.jsonl (un JSON por línea) y nunca
guardan el texto de la pregunta ni el de los documentos: solo longitudes,
conteos, nombres de archivo, huellas de prompt, tokens y tiempos.
"""

import json
import logging
import os
import re
import sys
import uuid
from datetime import datetime

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langgraph.types import Command

from grafo_supervision import app_despliegue
from indexar_corpus import MODELO_EMBEDDINGS, abrir_indice, actualizar_indice
from logging_rag import JsonFormatter, detectar_inyeccion, trace_id_var
from recuperacion import formatear_contexto
from registro_prompts import diff_prompts, registro
from registro_rag import medir

load_dotenv()

MODELO_CHAT = "gemini-3.1-flash-lite"
K = 3  # cuántos chunks recupera el retriever por consulta
PREGUNTA_EJEMPLO = "que hace el cliente si una llamada tarda demasiado"

NOMBRE_PROMPT = "prompt_rag"                       # nombre del prompt en el registro de versiones
ARCHIVO_PROMPT_ACTIVO = "prompt_activo.json"       # qué versión aprobada está en uso
ARCHIVO_LOGS = os.path.join("logs", "servicio_rag.jsonl")

SIN_CONTEXTO = "No tengo informacion suficiente y verificada para responder esto."
RESPUESTA_ERROR = "No pudimos procesar tu consulta en este momento. Intenta de nuevo mas tarde."

# ---------------------------------------------------------------------------
# Logging estructurado
# ---------------------------------------------------------------------------
# Un log JSON por evento, con el trace_id de la operación en curso. Siempre se
# escribe en logs/servicio_rag.jsonl; en la corrida de punta a punta también se
# muestra en la consola. El logger propaga hacia el logger raíz, así las
# pruebas (caplog) pueden revisarlo.
logger = logging.getLogger("servicio_rag")
logger.setLevel(logging.INFO)
os.makedirs(os.path.dirname(ARCHIVO_LOGS), exist_ok=True)
_archivo_logs = logging.FileHandler(ARCHIVO_LOGS, encoding="utf-8")
_archivo_logs.setFormatter(JsonFormatter())
logger.handlers = [_archivo_logs]

# Las librerías HTTP y de Google registran cada petición en nivel INFO/DEBUG.
# Se suben a WARNING para que ningún log ajeno al servicio quede en la salida.
for nombre in ("httpx", "httpx2", "httpcore", "google_genai", "chromadb", "urllib3"):
    logging.getLogger(nombre).setLevel(logging.WARNING)


def mostrar_logs_en_consola():
    """Agrega una salida por consola a los logs (además del archivo)."""
    consola = logging.StreamHandler(sys.stdout)
    consola.setFormatter(JsonFormatter())
    logger.addHandler(consola)


def evento(auditoria, nombre, nivel=logging.INFO, **campos):
    """Registra un evento en el log JSON y lo agrega a la traza de auditoría.

    Solo recibe datos que no exponen contenido: longitudes, conteos, nombres
    de archivo, huellas, tokens y tiempos.
    """
    logger.log(nivel, nombre, extra={"extra_data": {"evento": nombre, **campos}})
    auditoria.append({"evento": nombre, "trace_id": trace_id_var.get(), **campos})


# ---------------------------------------------------------------------------
# Filtro de inyección sobre la interfaz real de los documentos
# ---------------------------------------------------------------------------
def filtrar_documentos_sospechosos(documentos, auditoria):
    """Separa los documentos recuperados en limpios y descartados.

    El retriever de Chroma devuelve objetos Document de LangChain: el texto
    está en page_content y el nombre del archivo en metadata["fuente"].
    """
    limpios, descartados = [], []
    for d in documentos:
        coincidencias = detectar_inyeccion(d.page_content)
        if coincidencias:
            descartados.append(d)
            evento(auditoria, "documento_descartado_por_inyeccion", logging.WARNING,
                   fuente=d.metadata.get("fuente"), n_patrones=len(coincidencias))
        else:
            limpios.append(d)
    return limpios, descartados


# ---------------------------------------------------------------------------
# Citas: de los números [N] del modelo a los nombres de archivo
# ---------------------------------------------------------------------------
def fuentes_citadas(texto, citas):
    """Devuelve los archivos que corresponden a los números [N] del texto.

    citas es el mapa que arma formatear_contexto: {1: "doc0.md", 2: ...}.
    """
    numeros = {int(n) for n in re.findall(r"\[(\d+)\]", texto)}
    return sorted({citas[n] for n in numeros if n in citas})


# ---------------------------------------------------------------------------
# Versión del prompt en uso
# ---------------------------------------------------------------------------
_prompt_activo = None


def cargar_prompt_activo():
    """Lee qué versión del prompt debe usar el servicio.

    Por defecto es la primera versión registrada (la original). Si una versión
    nueva se aprobó en el punto de supervisión, su huella quedó guardada en
    prompt_activo.json y se usa esa, también en las ejecuciones siguientes.
    """
    versiones = [v for v in registro.versiones if v["nombre"] == NOMBRE_PROMPT]
    activa = versiones[0]
    try:
        with open(ARCHIVO_PROMPT_ACTIVO, encoding="utf-8") as f:
            datos = json.load(f)
        huella = datos.get("huella") if isinstance(datos, dict) else None
        activa = next((v for v in versiones if v["huella"] == huella), activa)
    except (FileNotFoundError, json.JSONDecodeError):
        pass  # sin archivo (o ilegible): se usa la versión original
    return activa


def prompt_activo():
    """Devuelve la versión del prompt en uso, cargándola una sola vez por proceso."""
    global _prompt_activo
    if _prompt_activo is None:
        _prompt_activo = cargar_prompt_activo()
    return _prompt_activo


def activar_prompt(version):
    """Pone en uso una versión aprobada y la guarda para las próximas ejecuciones."""
    global _prompt_activo
    _prompt_activo = version
    with open(ARCHIVO_PROMPT_ACTIVO, "w", encoding="utf-8") as f:
        json.dump({"nombre": version["nombre"], "huella": version["huella"],
                   "activado_en": datetime.now().isoformat(timespec="seconds")}, f)


# ---------------------------------------------------------------------------
# Una consulta completa
# ---------------------------------------------------------------------------
def responder(pregunta, vectorstore, modelo, prompt, k=K):
    """Recupera, filtra, arma el prompt, genera y cita las fuentes.

    prompt es una versión del registro (diccionario con "texto" y "huella").
    Nunca deja escapar una excepción: si algo falla (red, cuota, clave), lo
    registra con su tipo y devuelve una respuesta segura sin fuentes.
    """
    token = trace_id_var.set("trace-" + uuid.uuid4().hex[:8])  # un trace_id por consulta
    auditoria = []
    tiempos = {}
    try:
        # La huella del prompt deja trazado qué versión exacta produjo la respuesta
        evento(auditoria, "consulta_recibida", pregunta_len=len(pregunta),
               huella_prompt=prompt["huella"])

        # 1. Recuperación: embedding de la pregunta + búsqueda en el índice
        with medir(tiempos, "embed_y_busqueda"):
            documentos = vectorstore.as_retriever(search_kwargs={"k": k}).invoke(pregunta)
        evento(auditoria, "documentos_recuperados", n=len(documentos))

        # 2. Filtro de inyección ANTES de armar el prompt
        limpios, descartados = filtrar_documentos_sospechosos(documentos, auditoria)
        if not limpios:
            # Sin contexto confiable no se llama al modelo: no hay qué citar.
            evento(auditoria, "sin_contexto_confiable", logging.WARNING,
                   n_recuperados=len(documentos), n_descartados=len(descartados))
            return {"respuesta": SIN_CONTEXTO, "fuentes": [],
                    "trace_id": trace_id_var.get(), "auditoria": auditoria}

        # 3. Prompt con el contexto numerado y la instrucción de citar
        contexto, citas = formatear_contexto(limpios)
        texto_prompt = prompt["texto"].format(contexto=contexto, pregunta=pregunta)

        # 4. Generación. .text une los bloques de texto: Gemini 3 devuelve
        #    content como lista de bloques, no como un string.
        with medir(tiempos, "generacion"):
            mensaje = modelo.invoke(texto_prompt)
        texto = mensaje.text.strip()

        uso = mensaje.usage_metadata or {}
        evento(auditoria, "consumo_llm",
               input_tokens=uso.get("input_tokens"),
               output_tokens=uso.get("output_tokens"),
               total_tokens=uso.get("total_tokens"),
               tiempos_ms={etapa: round(s * 1000, 2) for etapa, s in tiempos.items()})

        # 5. Cita explícita: los archivos de los [N] que usó el modelo. Si el
        #    modelo no citó ningún número, se listan los archivos consultados.
        fuentes = fuentes_citadas(texto, citas)
        if fuentes:
            respuesta = f"{texto}\n\nFuentes: {', '.join(fuentes)}"
        else:
            fuentes = sorted(set(citas.values()))
            respuesta = f"{texto}\n\nFuentes consultadas: {', '.join(fuentes)}"

        evento(auditoria, "respuesta_generada", respuesta_len=len(respuesta),
               n_fuentes=len(fuentes))
        return {"respuesta": respuesta, "fuentes": fuentes,
                "trace_id": trace_id_var.get(), "auditoria": auditoria}

    except Exception as error:
        # Solo el tipo de error: el mensaje podría arrastrar contenido.
        evento(auditoria, "error_en_consulta", logging.ERROR, tipo=type(error).__name__)
        return {"respuesta": RESPUESTA_ERROR, "fuentes": [],
                "trace_id": trace_id_var.get(), "auditoria": auditoria}
    finally:
        trace_id_var.reset(token)  # el trace_id no se filtra a la siguiente consulta


# ---------------------------------------------------------------------------
# Arranque del servicio
# ---------------------------------------------------------------------------
_servicio = None


def iniciar_servicio():
    """Abre el índice persistido, lo completa si le faltan chunks y crea el modelo.

    Se ejecuta una sola vez por proceso; las consultas siguientes reutilizan
    el mismo índice y el mismo modelo.
    """
    global _servicio
    if _servicio is None:
        token = trace_id_var.set("trace-" + uuid.uuid4().hex[:8])  # el arranque tiene su propio trace_id
        try:
            embeddings = GoogleGenerativeAIEmbeddings(model=MODELO_EMBEDDINGS)
            vectorstore = abrir_indice(embeddings)
            agregados, existentes = actualizar_indice(vectorstore)
            estado = "indice_reutilizado" if agregados == 0 else "indice_actualizado"
            evento([], estado, chunks_agregados=agregados, chunks_existentes=existentes)
            modelo = ChatGoogleGenerativeAI(model=MODELO_CHAT)
            _servicio = (vectorstore, modelo)
        finally:
            trace_id_var.reset(token)
    return _servicio


def ejecutar(pregunta):
    """Punto de entrada de una consulta: inicia el servicio si hace falta y responde
    con la versión del prompt que esté en uso."""
    vectorstore, modelo = iniciar_servicio()
    return responder(pregunta, vectorstore, modelo, prompt_activo())


# ---------------------------------------------------------------------------
# Punto de supervisión humana: activar una versión nueva del prompt
# ---------------------------------------------------------------------------
def resumir_diff(anterior, nueva):
    """Junta las palabras agregadas y quitadas entre dos versiones del prompt."""
    lineas = diff_prompts(anterior, nueva)
    agregado = " ".join(l[1:] for l in lineas if l.startswith("+") and not l.startswith("+++"))
    quitado = " ".join(l[1:] for l in lineas if l.startswith("-") and not l.startswith("---"))
    return agregado, quitado


def revisar_version_nueva_del_prompt():
    """Muestra qué cambia en la última versión registrada y pide aprobarla.

    El grafo se detiene en interrupt() y no sigue hasta recibir la decisión de
    la persona (s o n). Si aprueba, la versión nueva pasa a usarse en las
    consultas siguientes y queda guardada en prompt_activo.json. Sin respuesta
    (entrada cerrada o Ctrl+C) la decisión es "no aprobado", la opción segura.
    """
    activa = prompt_activo()
    candidata = registro.ultima(NOMBRE_PROMPT)
    if candidata["huella"] == activa["huella"]:
        print(f"El prompt en uso ({activa['huella']}) ya es la última versión registrada: "
              "no hay nada pendiente de aprobar.")
        return None

    print(f"Prompt en uso:  {activa['huella']} ({activa['nota']})")
    print(f"Versión nueva:  {candidata['huella']} ({candidata['nota']}, "
          f"{candidata['autor']}, {candidata['fecha']})")
    agregado, quitado = resumir_diff(activa["texto"], candidata["texto"])
    if agregado:
        print("Agrega:", agregado)
    if quitado:
        print("Quita:", quitado)

    token = trace_id_var.set("trace-" + uuid.uuid4().hex[:8])
    try:
        config = {"configurable": {"thread_id": "despliegue-" + uuid.uuid4().hex[:8]}}
        pausado = app_despliegue.invoke({"huella_nueva": candidata["huella"], "aprobado": False},
                                        config=config)
        print("pausado, pendiente:", pausado["__interrupt__"][0].value)
        try:
            aprobado = input("¿Aprobar la nueva version del prompt? (s/n): ").strip().lower() == "s"
        except (EOFError, KeyboardInterrupt):
            print()
            aprobado = False
        final = app_despliegue.invoke(Command(resume=aprobado), config=config)
        print("estado final:", final)
        evento([], "despliegue_prompt", huella_propuesta=candidata["huella"],
               aprobado=final["aprobado"])
        if final["aprobado"]:
            activar_prompt(candidata)
            print(f"Las próximas consultas usan el prompt {candidata['huella']}.")
        return final
    finally:
        trace_id_var.reset(token)


# ---------------------------------------------------------------------------
# Consola interactiva
# ---------------------------------------------------------------------------
AYUDA = """Escribe tu pregunta y presiona Enter. Comandos:
  /prompt     revisar la versión nueva del prompt y aprobarla o rechazarla
  /auditoria  ver los eventos registrados de la última consulta
  /ayuda      ver esta ayuda
  /salir      terminar (también Ctrl+D o Ctrl+C)"""


def mostrar_respuesta(resultado):
    """Imprime la respuesta y una línea corta con trace_id, tokens y tiempo."""
    print()
    print(resultado["respuesta"])
    detalle = [resultado["trace_id"]]
    consumo = next((e for e in resultado["auditoria"] if e["evento"] == "consumo_llm"), None)
    if consumo:
        segundos = sum(consumo["tiempos_ms"].values()) / 1000
        detalle.append(f"{consumo['total_tokens']} tokens")
        detalle.append(f"{segundos:.1f} s")
    print(f"[{' · '.join(str(d) for d in detalle)}]")


def mostrar_auditoria(resultado):
    """Imprime los eventos registrados de una consulta, uno por línea."""
    if resultado is None:
        print("Todavía no hay consultas en esta sesión.")
        return
    for e in resultado["auditoria"]:
        print(json.dumps(e, ensure_ascii=False))
    print(f"(todos los eventos quedan también en {ARCHIVO_LOGS})")


def consola():
    """Bucle de preguntas y comandos. Devuelve el código de salida del proceso."""
    try:
        vectorstore, _ = iniciar_servicio()
        n_chunks = len(vectorstore.get()["ids"])
    except Exception as error:
        print(f"No se pudo iniciar el servicio ({type(error).__name__}). "
              "Revisa el entorno con: python verificar_entorno.py")
        return 1

    print(f"Servicio RAG listo. Índice: {n_chunks} chunks. "
          f"Prompt en uso: {prompt_activo()['huella']}.")
    print(AYUDA)

    ultima = None  # resultado de la última consulta, para /auditoria
    while True:
        try:
            linea = input("\nPregunta> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not linea:
            continue
        comando = linea.lower()
        if comando in ("/salir", "salir"):
            break
        if comando == "/ayuda":
            print(AYUDA)
        elif comando == "/prompt":
            revisar_version_nueva_del_prompt()
        elif comando == "/auditoria":
            mostrar_auditoria(ultima)
        elif linea.startswith("/"):
            print("Comando desconocido. Escribe /ayuda para ver los comandos.")
        else:
            try:
                ultima = ejecutar(linea)
            except KeyboardInterrupt:
                print("\nConsulta cancelada.")
                continue
            mostrar_respuesta(ultima)

    print("Proceso terminado sin errores.")
    return 0


# ---------------------------------------------------------------------------
# Corrida de punta a punta
# ---------------------------------------------------------------------------
def corrida_completa(pregunta):
    """Una consulta con sus logs en la consola, la respuesta completa en JSON y
    el punto de supervisión humana. Devuelve el código de salida del proceso."""
    mostrar_logs_en_consola()
    try:
        iniciar_servicio()
    except Exception as error:
        print(f"No se pudo iniciar el servicio ({type(error).__name__}). "
              "Revisa el entorno con: python verificar_entorno.py")
        return 1
    resultado = ejecutar(pregunta)
    print("--- respuesta completa del servicio ---")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))

    print("--- punto de supervision humana ---")
    revisar_version_nueva_del_prompt()
    print("Proceso terminado sin errores.")
    return 0


if __name__ == "__main__":
    argumentos = sys.argv[1:]
    if argumentos and argumentos[0] == "--consola":
        sys.exit(consola())
    # Sin argumentos se usa la pregunta de ejemplo; con argumentos, se unen como pregunta.
    sys.exit(corrida_completa(" ".join(argumentos) if argumentos else PREGUNTA_EJEMPLO))

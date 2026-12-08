"""Indexa el corpus y persiste los embeddings en Chroma, de forma incremental.

Cada chunk se guarda con metadata ("fuente") e id explícito y predecible
("doc0", "doc1", ...). Gracias a esos ids, volver a correr la indexación no
duplica nada: solo se calculan embeddings de los chunks cuyo id todavía no
está en el índice. Si el índice ya está completo, no se llama a la API.

Uso (desde la raíz del proyecto, con el entorno virtual activo):
    python indexar_corpus.py

El servicio (servicio_rag.py) importa estas mismas funciones para abrir o
completar el índice al arrancar.
"""

from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

# Carpeta donde Chroma guarda el índice en disco (ignorada por Git).
PERSIST_DIRECTORY = "vectorstore/"

# Modelo de embeddings. Indexar y consultar deben usar SIEMPRE el mismo modelo:
# vectores de modelos distintos no son comparables entre sí.
MODELO_EMBEDDINGS = "models/gemini-embedding-001"

# Corpus: 5 documentos cortos sobre la miniaplicación del curso.
corpus = [
    "El cliente reintenta hasta 3 veces ante un TimeoutError, con espera creciente.",
    "Los errores de autenticacion nunca se reintentan: fallan de inmediato con un "
    "ValueError.",
    "El costo de cada llamada se calcula a partir de totalTokenCount y la tarifa "
    "vigente por cada 1000 tokens.",
    "El agente de la Unidad 2.4 decide por si mismo que herramienta usar, segun la "
    "descripcion de cada una.",
    "Las pruebas unitarias del cliente usan mocks, de forma que la suite completa "
    "corre en menos de un segundo.",
]

# Splitter recursivo: respeta los cortes naturales del texto. Con chunk_size=200
# ningún documento de este corpus se parte, así que hay un chunk por documento.
splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=30)


def construir_chunks():
    """Parte cada documento en chunks y les asigna metadata e id explícito.

    Devuelve dos listas alineadas: los chunks (objetos Document) y sus ids.
    Un documento que cabe en un solo chunk recibe el id "docN"; si se parte en
    varios, cada parte recibe "docN_0", "docN_1", etc.
    """
    chunks, ids = [], []
    for i, texto in enumerate(corpus):
        partes = splitter.create_documents([texto], metadatas=[{"fuente": f"doc{i}.md"}])
        if len(partes) == 1:
            ids.append(f"doc{i}")
        else:
            ids.extend(f"doc{i}_{j}" for j in range(len(partes)))
        chunks.extend(partes)
    return chunks, ids


def abrir_indice(embeddings):
    """Se reconecta al índice persistido en disco, sin recalcular embeddings."""
    return Chroma(persist_directory=PERSIST_DIRECTORY, embedding_function=embeddings)


def actualizar_indice(vectorstore):
    """Agrega al índice solo los chunks cuyo id todavía no existe en él.

    Devuelve (agregados, existentes): cuántos chunks se indexaron ahora y
    cuántos ya estaban. Con el índice completo, agregados es 0 y no se hace
    ninguna llamada a la API de embeddings.
    """
    chunks, ids = construir_chunks()
    existentes = set(vectorstore.get()["ids"])
    nuevos = [(chunk, id_) for chunk, id_ in zip(chunks, ids) if id_ not in existentes]
    if nuevos:
        vectorstore.add_documents(
            [chunk for chunk, _ in nuevos],
            ids=[id_ for _, id_ in nuevos],
        )
    return len(nuevos), len(existentes)


if __name__ == "__main__":
    embeddings = GoogleGenerativeAIEmbeddings(model=MODELO_EMBEDDINGS)
    vectorstore = abrir_indice(embeddings)
    agregados, existentes = actualizar_indice(vectorstore)
    total = vectorstore._collection.count()
    print(f"Chunks agregados: {agregados}, ya existentes: {existentes}, total en el indice: {total}")

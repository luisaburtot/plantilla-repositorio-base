"""Indexa el corpus y persiste los embeddings en Chroma.

Cada chunk se guarda con metadata ("fuente") e id explícito ("doc0", "doc1", ...).

IMPORTANTE: borra la carpeta vectorstore/ antes de volver a correr este
script. from_documents no reemplaza entradas: agrega duplicados.

Uso (desde la raíz del proyecto, con el entorno virtual activo):
    python indexar_corpus.py
"""

from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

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

metadatas = [{"fuente": f"doc{i}.md"} for i in range(len(corpus))]
ids = [f"doc{i}" for i in range(len(corpus))]

# Splitter recursivo: respeta los cortes naturales del texto. Con chunk_size=200
# ningún documento de este corpus se parte, así que hay un id por chunk.
splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=30)
chunks = splitter.create_documents(corpus, metadatas=metadatas)

embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    ids=ids,
    persist_directory="vectorstore/",
)
print(f"Indexados {len(chunks)} chunks en vectorstore/, con metadata e ids")

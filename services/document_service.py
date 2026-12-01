import os
import gc
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

INDEX_DIR = "faiss_index"
_cached_vectorstore = None

def create_vector_store():
    global _cached_vectorstore
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small", chunk_size=30)
    splitter = RecursiveCharacterTextSplitter(chunk_size=1800, chunk_overlap=100)
    vectorstore = None

    if not os.path.exists("documentos"):
        return None

    for root, _, files in os.walk("documentos"):
        for file in sorted(files):
            if not file.endswith(".txt"):
                continue
            ruta = os.path.join(root, file)
            with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
                texto = f.read()
            if not texto.strip():
                continue

            chunks = splitter.split_text(texto)
            del texto
            gc.collect()

            batch_size = 30
            for i in range(0, len(chunks), batch_size):
                batch_chunks = chunks[i:i + batch_size]
                docs = [Document(page_content=c, metadata={"source": file}) for c in batch_chunks]

                if vectorstore is None:
                    vectorstore = FAISS.from_documents(docs, embeddings)
                else:
                    vectorstore.add_documents(docs)

                del docs, batch_chunks
                gc.collect()

            del chunks
            gc.collect()

    if vectorstore:
        vectorstore.save_local(INDEX_DIR)
        _cached_vectorstore = vectorstore
    return vectorstore

def get_vector_store():
    global _cached_vectorstore
    if _cached_vectorstore is not None:
        return _cached_vectorstore

    embeddings = OpenAIEmbeddings(model="text-embedding-3-small", chunk_size=30)
    if os.path.exists(os.path.join(INDEX_DIR, "index.faiss")):
        _cached_vectorstore = FAISS.load_local(
            INDEX_DIR,
            embeddings,
            allow_dangerous_deserialization=True
        )
        return _cached_vectorstore

    return create_vector_store()
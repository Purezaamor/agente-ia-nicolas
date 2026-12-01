import os
import gc
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

def create_vector_store():
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small", chunk_size=40)
    splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=100)
    vectorstore = None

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

            # Procesar de a 40 fragmentos por vez para no superar los 512 MB de RAM en Render
            batch_size = 40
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
        vectorstore.save_local("faiss_index")
    return vectorstore
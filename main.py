from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Tuple
import chromadb
from sentence_transformers import SentenceTransformer
from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection("documents")

embedder = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))


class ChatRequest(BaseModel):
    message: str
    history: List[Tuple[str, str]] = []


@app.get("/health")
def health():
    return {"status": "ok", "doc_chunks": collection.count()}


@app.post("/chat")
def chat(req: ChatRequest):
    if collection.count() == 0:
        raise HTTPException(status_code=400, detail="No documents ingested yet. Run ingest.py first.")

    query_embedding = embedder.encode(req.message).tolist()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(8, collection.count()),
    )

    context = "\n\n".join(results["documents"][0]) if results["documents"] else ""

    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful assistant. Answer questions using only the documents provided below. "
                "If the answer is not in the documents, say so clearly.\n\n"
                f"Documents:\n{context}"
            ),
        }
    ]

    for user_msg, assistant_msg in req.history:
        messages.append({"role": "user", "content": user_msg})
        messages.append({"role": "assistant", "content": assistant_msg})

    messages.append({"role": "user", "content": req.message})

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        temperature=0.1,
    )

    answer = response.choices[0].message.content
    return {"answer": answer}

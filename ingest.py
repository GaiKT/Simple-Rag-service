import chromadb
from sentence_transformers import SentenceTransformer
import pdfplumber
import os
import re
import sys

chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection("documents")
embedder = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

CHUNK_SIZE = 1000
# Pattern: "ข้อ 1." / "ข้อ 1.1" / "1." / "1.1" at start of line
SECTION_PATTERN = re.compile(r"(?=(?:ข้อ\s*)?\d+(?:\.\d+)*\.?\s)", re.MULTILINE)


def chunk_text(text: str) -> list[str]:
    # Split on section headings first
    parts = SECTION_PATTERN.split(text)
    chunks = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        # If a section is too long, fall back to fixed-size sub-chunks
        if len(part) <= CHUNK_SIZE:
            chunks.append(part)
        else:
            for i in range(0, len(part), CHUNK_SIZE - 100):
                sub = part[i : i + CHUNK_SIZE].strip()
                if sub:
                    chunks.append(sub)
    return chunks


def table_to_text(table: list) -> str:
    rows = []
    for row in table:
        cells = [str(c).strip() if c else "" for c in row]
        rows.append(" | ".join(cells))
    return "\n".join(rows)


def load_pdf(path: str) -> str:
    pages = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            # Extract tables first, replace with text representation
            tables = page.extract_tables()
            page_text = page.extract_text() or ""
            for table in tables:
                page_text += "\n" + table_to_text(table)
            pages.append(page_text)
    return "\n".join(pages)


def load_text(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def ingest_file(path: str):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        text = load_pdf(path)
    elif ext in (".txt", ".md"):
        text = load_text(path)
    else:
        print(f"Skip {path}: unsupported format (use .pdf, .txt, .md)")
        return

    chunks = chunk_text(text)
    if not chunks:
        print(f"Skip {path}: no text extracted")
        return

    embeddings = embedder.encode(chunks).tolist()
    filename = os.path.basename(path)
    ids = [f"{filename}__{i}" for i in range(len(chunks))]

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=chunks,
        metadatas=[{"source": filename} for _ in chunks],
    )
    print(f"OK {filename}: {len(chunks)} chunks")


if __name__ == "__main__":
    if len(sys.argv) >= 2:
        for path in sys.argv[1:]:
            ingest_file(path)
    else:
        docs_dir = "./docs"
        if not os.path.isdir(docs_dir):
            print("No docs/ folder found. Create it and put your files there.")
            sys.exit(1)
        files = [f for f in os.listdir(docs_dir) if not f.startswith(".")]
        if not files:
            print("docs/ is empty.")
            sys.exit(1)
        for fname in files:
            ingest_file(os.path.join(docs_dir, fname))

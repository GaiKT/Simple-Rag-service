# RAG Chatbot Microservice → Next.js

## Stack

| ส่วน | เลือก |
|---|---|
| Backend | Python FastAPI |
| LLM | Groq API (`llama-3.3-70b-versatile`) |
| Vector Store | ChromaDB (SQLite backend) |
| Embedding | `paraphrase-multilingual-MiniLM-L12-v2` (รองรับภาษาไทย) |
| PDF Parser | `pdfplumber` (รองรับตาราง) |
| Frontend | Next.js (เรียก `/chat` API) |

## Architecture

```
Next.js  ──POST /chat──►  FastAPI  ──►  ChromaDB (retrieve chunks)
                              │
                              └──►  Groq API (generate answer)
```

- History เก็บฝั่ง client (Next.js session) ส่งมาใน request
- ChromaDB + SQLite persistent บน disk — ต้อง mount volume ถ้าใช้ Docker
- Ingest ทำครั้งเดียวโดยเจ้าของ ไม่มี upload UI

## Files

```
chatbot/
├── main.py       # FastAPI service
├── ingest.py     # script index เอกสาร
├── chat.py       # terminal client (test)
├── requirements.txt
├── .env          # GROQ_API_KEY=...
└── docs/         # วางเอกสารไว้ที่นี่
```

## Chunking Strategy

ตัด chunk ตามโครงสร้างเอกสารก่อน ไม่ใช่ตามจำนวนตัวอักษร:
- Pattern: `ข้อ 1.` / `1.1` = แต่ละ chunk = 1 หัวข้อ
- ถ้า section ยาวเกิน 1000 chars → ตัด sub-chunk overlap 100

## Retrieval Settings

- `n_results=8` — ดึง 8 chunks ต่อ query
- Embedding: multilingual สำหรับภาษาไทย

## เอกสาร

- **PDF** — ใช้ `pdfplumber` extract ตารางเป็น `col1 | col2 | col3`
- **Markdown** — plain text ตรงๆ chunk แม่น แนะนำถ้าสรุปข้อมูลได้
- **Plain text** — รองรับ `.txt`, `.md`

## Connect Next.js

เพิ่ม CORS ใน `main.py`:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-nextjs-domain.com"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)
```

เรียก API จาก Next.js:

```typescript
const res = await fetch("http://localhost:8000/chat", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ message, history }),
});
const { answer } = await res.json();
```

History format: `[ ["user msg", "bot reply"], ... ]`

## Deploy บน VPS

```bash
# 1. install
pip install -r requirements.txt

# 2. set env
cp .env.example .env  # ใส่ GROQ_API_KEY

# 3. ingest เอกสาร
python ingest.py

# 4. run service
uvicorn main:app --host 0.0.0.0 --port 8000
```

Docker — ต้อง mount `chroma_db/` เป็น volume ไม่งั้น index หายตอน restart:

```yaml
volumes:
  - ./chroma_db:/app/chroma_db
```

## ปัญหาที่เจอและวิธีแก้

| ปัญหา | สาเหตุ | แก้ |
|---|---|---|
| ตอบข้อมูลผิดหัวข้อ | chunk ตัดกลางหัวข้อ | chunk ตาม section pattern |
| ข้อมูลในตารางผิด | pypdf แปลงตารางไม่ได้ | เปลี่ยนเป็น pdfplumber |
| ภาษาไทย embedding ไม่แม่น | MiniLM-L6 trained ภาษาอังกฤษ | เปลี่ยนเป็น multilingual model |
| protobuf error | TensorFlow + ChromaDB conflict | `pip install "protobuf==3.20.3"` |

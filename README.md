# RAG Chatbot Microservice

FastAPI service ตอบคำถามจากเอกสาร PDF / Markdown / plain text รองรับภาษาไทย

## Requirements

- Python 3.10+
- [Groq API key](https://console.groq.com) (ฟรี)

## Setup

```bash
pip install -r requirements.txt

cp .env.example .env
# แก้ .env ใส่ GROQ_API_KEY
```

## วิธีใช้

**1. วางเอกสารใน `docs/`** (.pdf, .txt, .md)

**2. Index เอกสาร**
```bash
python ingest.py
```

หรือระบุไฟล์เองได้:
```bash
python ingest.py docs/manual.pdf docs/notes.txt
```

**3. รัน API server**
```bash
uvicorn main:app --reload
```

**4. คุยผ่าน terminal**
```bash
python chat.py
```

Commands ใน chat: `clear` รีเซ็ต history, `exit` ออก

## API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | status + จำนวน chunks |
| POST | `/chat` | ส่งคำถาม รับคำตอบ |

### POST `/chat`

```json
{
  "message": "ข้อ 2.1 คืออะไร",
  "history": [
    ["คำถามก่อนหน้า", "คำตอบก่อนหน้า"]
  ]
}
```

Response:
```json
{ "answer": "..." }
```

## Connect กับ Next.js

เพิ่ม CORS ใน `main.py` แล้วเรียก:

```typescript
const res = await fetch("http://localhost:8000/chat", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ message, history }),
});
const { answer } = await res.json();
```

## Deploy บน VPS

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

ถ้าใช้ Docker ต้อง mount `chroma_db/` เป็น volume:
```yaml
volumes:
  - ./chroma_db:/app/chroma_db
```

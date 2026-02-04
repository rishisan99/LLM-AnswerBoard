# LLM-AnswerBoard

**Multi-Model AI Answer Evaluation Platform (Streaming + RAG)**

LLM-AnswerBoard is a **production-style AI system** that runs the same question across multiple LLMs in parallel, streams their responses live, and uses an **AI judge** to select the best answer with reasoning. It also supports **Retrieval-Augmented Generation (RAG)** over user-uploaded documents with automatic indexing.

This project demonstrates **end-to-end AI system design**, from ingestion and embeddings to streaming inference, evaluation, and UI orchestration.

---

## Key Features

### Multi-Model Parallel Inference

- Runs the same query simultaneously on:
    - **ChatGPT (OpenAI)**
    - **Claude (Anthropic)**
    - **Gemini (Google)**

- Streams responses token-by-token in real time

### AI Judge with Streaming Verdict

- A dedicated **judge LLM** evaluates all model outputs
- Streams judge reasoning live
- Produces a **final structured verdict**:

    ```
    Chosen Model:
    Reason:
    Chosen Answer:
    ```

- Verdict is locked once finalized (no UI instability)

### Retrieval-Augmented Generation (RAG)

- Upload `.pdf`, `.txt`, `.docx` documents via UI
- Automatic chunking + embeddings
- Vector search during question answering
- Inline citations and retrieval debug panel

### Automatic Index Management

- Detects document changes at server startup
- Auto-ingests and rebuilds index only when needed
- Prevents unnecessary recomputation

### Real-Time Streaming (SSE)

- Server-Sent Events for:
    - Model responses
    - Judge reasoning
    - Final verdict

- Low-latency, production-safe streaming design

### Run History & Reproducibility

- All runs are stored with:
    - Question
    - Model answers
    - Verdict
    - Citations
    - Debug metadata

- Reload any previous run into the UI

---

## Architecture Overview

```
Frontend (Next.js + MUI)
   |
   |  SSE (Streaming)
   v
FastAPI Backend
   |
   ├── Parallel LLM Calls (OpenAI / Claude / Gemini)
   ├── Judge Model (Ollama / Local LLM)
   ├── RAG Pipeline
   │     ├── Document loaders
   │     ├── Chunking
   │     ├── Embeddings
   │     └── Vector search
   |
   └── Run Store (JSONL)
```

---

## Project Structure

```
LLM_AnswerBoard/
├── backend/
│   ├── src/
│   │   ├── api/              # FastAPI routes
│   │   ├── core/             # RAG, LLM, judge, pipelines
│   │   ├── services/         # Streaming & orchestration
│   ├── data/
│   │   ├── docs/             # Uploaded documents (runtime)
│   │   ├── index/            # Vector index (runtime)
│   │   └── runs.jsonl        # Run history
│   └── Dockerfile
│
├── frontend/
│   ├── app/                  # Next.js App Router
│   ├── components/           # UI components
│   ├── lib/                  # SSE client, types
│   └── Dockerfile
│
├── docker-compose.yml
├── setup.py
└── README.md
```

---

## Getting Started

### Clone the Repository

```bash
git clone https://github.com/your-username/AnswerBoard_L5.git
cd AnswerBoard_L5
```

### Backend Setup

```bash
cd backend
pip install -r requirements.txt
uvicorn src.api.app:app --reload
```

Backend runs at:

```
http://localhost:8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at:

```
http://localhost:3000
```

---

## Using RAG

1. Upload documents (`.pdf`, `.txt`, `.docx`)
2. Auto-ingest runs at server startup if files changed
3. Enable **“Enable RAG”** in the UI
4. Ask questions grounded in uploaded content
5. View citations and retrieval debug output

---

## 🧪 Example Use Cases

- Compare LLM answer quality objectively
- Evaluate hallucinations vs grounded answers
- Test document-aware QA systems
- Study prompt sensitivity across models
- Build AI evaluation dashboards

---

## 🛠️ Tech Stack

**Backend**

- Python, FastAPI
- Server-Sent Events (SSE)
- Vector embeddings
- Ollama (local judge model)

**Frontend**

- Next.js (App Router)
- Material UI
- Real-time streaming UI

**AI / ML**

- OpenAI, Anthropic, Gemini APIs
- RAG pipeline with embeddings
- LLM-based answer judging

---

## 👤 Author

**M J A R Santhosh**
AI / ML Engineer
GitHub: [https://github.com/rishisan99](https://github.com/rishisan99)
LinkedIn: [https://www.linkedin.com/in/santhosh-rishi-5b1360279](https://www.linkedin.com/in/santhosh-rishi-5b1360279)

---

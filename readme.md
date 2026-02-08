# AnswerBoard (Layer 5)

Multi-model LLM evaluation platform with real-time streaming, RAG grounding, and judge-based answer selection.

## Summary

- Built a production-style AI system that runs one prompt across multiple LLM providers in parallel (OpenAI, Anthropic, Gemini) and streams token-level responses in real time.
- Implemented a judge pipeline (local Ollama model) to compare candidate answers and generate a final structured verdict with selected model, rationale, and chosen response.
- Designed and integrated a RAG workflow (document upload, chunking, embeddings, vector retrieval, citations, debug traces).
- Added automatic index lifecycle management with file fingerprinting and conditional re-ingestion to avoid unnecessary compute.
- Added run persistence (`JSONL`) for reproducibility, history replay, and evaluation audits.

## Product Demo (Screenshots)

### Non-RAG mode

![Non-RAG Screen](screenshots/Screenshot%20non%20rag.png)

### RAG mode enabled

![RAG Screen](screenshots/Screenshot%20with%20rag.png)

### RAG citations and retrieval evidence

![RAG Citations](screenshots/Screenshot%20rag%20citations.png)

## Core Features

- Parallel multi-model inference with streaming outputs.
- Real-time judge reasoning and final verdict.
- Optional RAG grounding from uploaded `.pdf`, `.txt`, `.docx` files.
- Inline citations and retrieval debug snippets.
- Auto-ingest at startup only when docs changed or index is missing.
- Run history API for listing and loading prior evaluations.

## Architecture

```text
Next.js Frontend
  -> SSE / REST
FastAPI Backend
  -> Parallel model calls (OpenAI / Anthropic / Gemini)
  -> Judge model (Ollama local endpoint)
  -> RAG ingestion + vector search
  -> JSONL run store
```

## Tech Stack

- Backend: Python, FastAPI, NumPy, pypdf, python-docx, SSE.
- Frontend: Next.js, React, MUI.
- LLM/AI: OpenAI, Anthropic, Gemini, Ollama.
- Storage: `npy/json/jsonl` file-based runtime artifacts.

## Project Structure

```text
backend/
  src/api/                  # FastAPI routers
  src/deps/                 # Dependency container (config, clients, retriever)
  src/core/pipeline/        # Ingest + RAG orchestration
  src/core/components/      # LLM, ingest, retrieval, vectorstore, UI helpers
  data/docs/                # Uploaded docs
  data/index/               # Vector index artifacts
  data/runs.jsonl           # Run history
frontend/
  app/ components/ lib/     # Next.js app and SSE client
screenshots/                # Product demo images
```

## API Surface (High-Level)

- `GET /health` health check.
- `POST /ask/stream` stream model outputs + judge updates.
- `GET /runs` list recent runs.
- `GET /runs/{run_id}` fetch full run details.
- `GET /rag/status` index status.
- `POST /rag/upload` upload docs.
- `POST /rag/ingest` build/rebuild vector index.

## Local Setup

### 1) Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn src.api.app:app --reload --host 0.0.0.0 --port 8000
```

Backend URL: `http://localhost:8000`  
Swagger: `http://localhost:8000/docs`

### 2) Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend URL: `http://localhost:3000`

## Environment Variables

Set these in `.env` (project root or backend context):

```bash
OPENAI_API_KEY=...
ANTHROPIC_API_KEY=...
GOOGLE_API_KEY=...
```

Judge model is expected at local Ollama OpenAI-compatible endpoint:
`http://localhost:11434/v1`

## Author

M J A R Santhosh  
GitHub: [rishisan99](https://github.com/rishisan99)  
LinkedIn: [santhosh-rishi-5b1360279](https://www.linkedin.com/in/santhosh-rishi-5b1360279)

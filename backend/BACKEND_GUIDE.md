# Backend Guide (FastAPI)

This guide explains your backend code in simple terms so you can confidently explain it in interviews.

## 1. Revision Plan

1. Learn the big picture first (request flow + architecture).
2. Learn folder-by-folder responsibilities.
3. Learn file-by-file purpose.
4. Learn key methods/functions you may be asked to explain.
5. Practice 2-minute and 30-second explanations.

## 2. Big Picture Architecture

This backend is an **AnswerBoard API** built with **FastAPI**.

It does 4 main things:

1. Accepts questions from users.
2. Calls 3 LLMs (ChatGPT, Claude, Gemini) in parallel and streams outputs.
3. Optionally uses RAG (retrieve relevant chunks from uploaded docs).
4. Judges which model answer is best and stores run history.

## 3. End-to-End Request Flow (Easy Story)

1. Client calls `POST /ask/stream`.
2. `routes_ask.py` validates input and starts SSE streaming.
3. `ask_runner.ask(...)` runs 3 model streams in parallel.
4. If RAG is enabled, retriever finds top chunks from vector index.
5. Prompt is built with question + optional RAG context.
6. Partial model outputs are streamed live to client.
7. Judge model (Ollama) picks best model and gives reason.
8. Run record is saved to `data/runs.jsonl`.
9. Final verdict + run_id are streamed back.

## 4. Folder-by-Folder Overview

### `backend/src/api`

FastAPI entrypoint and routes.

### `backend/src/deps`

Global dependency container (config, API clients, run store, retriever lifecycle).

### `backend/src/core`

Core app logic:

1. `config` for app configuration.
2. `entity` for dataclasses/types.
3. `pipeline` for orchestration.
4. `components` for modular building blocks (LLM, ingest, retrieval, vectorstore, RAG helpers, UI helpers).
5. `utils` for path/time/stream/run store helpers.
6. `logging` for shared logger.

### `backend/src/services`

Service layer (currently only `sse.py` has logic; others are placeholders).

### `backend/src/schemas`

Pydantic schema area (currently empty files).

## 5. File-by-File Explanation

## A) API Layer

### `backend/src/api/app.py`

Purpose:

1. Creates FastAPI app.
2. Adds CORS config for frontend localhost origins.
3. Registers routers: health, rag, ask, runs.
4. On startup, auto-checks whether index needs ingest.

Key idea:
`container.ensure_index_up_to_date()` rebuilds index only when needed.

### `backend/src/api/routes_health.py`

Purpose:

1. `GET /health` returns `{ok: true}`.
2. `GET /` returns API metadata.

Interview line:
"This is a lightweight liveness and root info route."

### `backend/src/api/routes_ask.py`

Purpose:

1. Defines input model `AskIn`.
2. Exposes `POST /ask/stream`.
3. Streams Server-Sent Events (SSE) to client.

Key class:
`AskIn` includes `question`, `rag_enabled`, `top_k`, `temperature`, `max_tokens`, `manual_context`.

Key method:
`stream(inp)` calls `ask_runner.ask(...)`, tracks incremental changes, emits:

1. `update` events (partial model text, judge progress, citations, debug, run_id).
2. `done` event when complete.

### `backend/src/api/routes_rag.py`

Purpose:

1. `GET /rag/status` gives index status payload.
2. `POST /rag/upload` saves uploaded docs (`.pdf/.txt/.docx`).
3. `POST /rag/ingest` builds/rebuilds vector index.

Key class:
`IngestIn(force: bool)` lets user force index rebuild.

### `backend/src/api/routes_runs.py`

Purpose:

1. `GET /runs` lists recent runs.
2. `GET /runs/{run_id}` returns full saved run details.

---

## B) Dependency Container

### `backend/src/deps/container.py`

Purpose:

1. Loads config (`cfg`) and bootstraps directories.
2. Creates shared `APIClients`, `RunStore`, and global `retriever`.
3. Refreshes retriever if index files exist.
4. Tracks document manifest and decides if re-ingest is needed.

Key methods:

1. `refresh_retriever()` loads retriever when `vecs.npy` and `meta.json` exist.
2. `get_retriever()` returns current retriever.
3. `ensure_index_up_to_date()` does ingest only if index missing or docs changed.
4. `index_status_message()` human-readable status string.

---

## C) Config, Entities, Constants, Logging, Utils

### `backend/src/core/config/configuration.py`

Purpose:

1. `load_config()` creates `AppConfig` with model list and defaults.
2. `bootstrap(cfg)` ensures required folders exist.

Important defaults:

1. Models: GPT-4.1-mini, Claude Sonnet 4.5, Gemini 2.0 Flash.
2. Judge model: `llama3.2:latest` (via local Ollama endpoint).

### `backend/src/core/constants/constants.py`

Purpose:
Stores default constant values like temperature, max tokens, judge model, RAG instruction text.

### `backend/src/core/entity/config_entity.py`

Purpose:
Defines shared dataclasses and interfaces.

Key dataclasses:

1. `ModelSpec`: model identity (`name/provider/model`).
2. `Chunk`: ingested text unit + source + page + chunk_id.
3. `RetrievedChunk`: `Chunk` + similarity score.
4. `RAGConfig`: ingest/retrieval/index settings.
5. `AppConfig`: app-wide settings.
6. `LLMResponse`: standardized chat result.

Key protocol:
`LLMChatClient` documents expected `chat(...)` method shape.

### `backend/src/core/logging/logger.py`

Purpose:
Creates reusable logger writing to both `logs/app.log` and console.

### `backend/src/core/logging/__init__.py`

Purpose:
Exports `get_logger`.

### `backend/src/core/utils/paths.py`

Purpose:

1. `ensure_dirs(...)` create folders if missing.
2. `exists(path)` path existence check.

### `backend/src/core/utils/run_store.py`

Purpose:
Simple JSONL storage for run history.

Key methods:

1. `append(record)` add run.
2. `list_last(n)` return latest runs.
3. `get_by_id(run_id)` fetch one run.

### `backend/src/core/utils/streaming.py`

Purpose:
Runs stream producers in background threads and pushes tokens/events to a queue.

Key parts:

1. `StreamEvent` dataclass (`delta`, `done`, `error`).
2. `start_stream_thread(...)` executes streaming with timeout safety.

### `backend/src/core/utils/time.py`

Purpose:

1. `now_iso_utc()` timestamp for run creation.
2. `ms(t0)` elapsed milliseconds helper.

---

## D) Pipeline Layer

### `backend/src/core/pipeline/answerboard_pipeline.py`

Purpose:
Build final LLM messages from:

1. system prompt
2. user question
3. optional RAG context block.

### `backend/src/core/pipeline/ingest_pipeline.py`

Purpose:
Main indexing pipeline for RAG.

What it does:

1. Scans docs in `cfg.rag.data_dir`.
2. Loads file text (`pdf/txt/docx`).
3. Splits into chunks.
4. Reuses cached embeddings if available.
5. Embeds new chunks using OpenAI embeddings.
6. Saves vectors/meta/manifest/cache.
7. Saves index state fingerprint.
8. Skips work if files + index config unchanged.

### `backend/src/core/pipeline/rag_pipeline.py`

Purpose:
Builds retriever object from saved vector store + embedder.

---

## E) Core Components

## E1) LLM Components

### `backend/src/core/components/llm/api_clients.py`

Purpose:
Creates API clients and standard chat/stream methods.

Providers configured:

1. OpenAI.
2. Anthropic (through OpenAI-compatible client wrapper).
3. Gemini (OpenAI-compatible endpoint).
4. Ollama local endpoint (`http://localhost:11434/v1`) for judge.

Key methods:

1. `chat(...)` non-stream response.
2. `stream_chat(...)` token stream generator.

### `backend/src/core/components/llm/responders.py`

Purpose:
Thin wrapper `stream_answer(...)` around API streaming call.

### `backend/src/core/components/llm/judge.py`

Purpose:
Fallback/legacy heuristic judge (chooses longest non-empty answer).
Note:
Current main judge path is in `ui/ask_runner.py` + `ui/judge_helpers.py`.

## E2) Embedding/Retrieval/Vector Store

### `backend/src/core/components/embeddings/embedder.py`

Purpose:
`OpenAIEmbedder` turns text list into embedding vectors (`float32 numpy array`).

### `backend/src/core/components/retrieval/retriever.py`

Purpose:
`Retriever.search(query, top_k)`:

1. Embeds query.
2. Computes cosine similarity vs all stored vectors.
3. Returns top-k `RetrievedChunk`.

### `backend/src/core/components/vectorstore/store.py`

Purpose:
Stores vectors and metadata to disk.

Key methods:

1. `save()` writes `vecs.npy`, `meta.json`, `manifest.json`.
2. `load()` loads them.
3. `upsert(...)` appends vectors/chunk metadata.

### `backend/src/core/components/vectorstore/versioning.py`

Purpose:
Manifest/version compatibility checks.

Key methods:

1. `build_manifest(...)`.
2. `is_compatible(...)` checks index version, embedding model, chunk params.

## E3) Ingest Helpers

### `backend/src/core/components/ingest/chunker.py`

Purpose:
`chunk_text(...)` creates overlapping text chunks.

### `backend/src/core/components/ingest/pdf_loader.py`

Purpose:
Reads PDF pages via `pypdf` and returns one `Chunk` per page.

### `backend/src/core/components/ingest/text_loader.py`

Purpose:
Reads `.txt` file into one `Chunk`.

### `backend/src/core/components/ingest/docx_loader.py`

Purpose:
Reads `.docx` paragraphs (python-docx) into one `Chunk`.

### `backend/src/core/components/ingest/file_hash.py`

Purpose:
SHA-256 helpers for file/text fingerprints.

### `backend/src/core/components/ingest/jsonio.py`

Purpose:
Simple JSON read/write wrappers.

### `backend/src/core/components/ingest/emb_cache.py`

Purpose:
Embedding cache helpers (`load/save/get/put`) to avoid recomputing vectors.

## E4) RAG Presentation Helpers

### `backend/src/core/components/rag/prompt_builder.py`

Purpose:
Builds text block (`[1] source ...`) inserted into LLM prompt.

### `backend/src/core/components/rag/citations.py`

Purpose:
Builds markdown citations list from retrieved chunks.

### `backend/src/core/components/rag/debug.py`

Purpose:
Builds debug markdown showing score + snippet for retrieved chunks.

## E5) UI Helpers Used by API Flow

### `backend/src/core/components/ui/ask_runner.py`

Purpose:
This is the most important orchestration file.

What `ask(...)` does:

1. Validates question and RAG readiness.
2. Retrieves chunks when RAG enabled.
3. Combines vector context + manual uploaded context.
4. Builds messages.
5. Streams 3 model calls in parallel using queue/threads.
6. Streams incremental status for each model.
7. Runs judge stream over candidate answers.
8. Parses judge result and builds final verdict text.
9. Saves run record with answers/verdict/citations/debug/meta.
10. Yields final payload with `run_id`.

Other helpers:

1. `_parse_strict_choice(...)` parser for chosen model format.
2. `_verdict_text(...)` standard verdict display.
3. `truncate_question(...)` protects prompt length.

### `backend/src/core/components/ui/judge_helpers.py`

Purpose:

1. Defines strict judge prompt format.
2. Builds judge messages from candidate answers.
3. Parses judge transcript into `(chosen, reason, final_answer_placeholder)`.

### `backend/src/core/components/ui/status_helpers.py`

Purpose:
Generates stream status badges and model output header formatting.

### `backend/src/core/components/ui/index_controls.py`

Purpose:
Index status and fingerprint/state management.

Key methods:

1. `docs_fingerprint(cfg)` hash of docs folder state.
2. `save_index_state(...)`, `load_index_state(...)`.
3. `index_status_md(...)` and `index_status_payload(...)`.
4. `ingest_build(...)` wrapper around ingest.

### `backend/src/core/components/ui/history_helpers.py`

Purpose:
Helpers for run history dropdown/load (primarily for Gradio-style UI).

### `backend/src/core/components/ui/upload_controls.py`

Purpose:
Saves uploaded files into docs directory with extension filtering.

### `backend/src/core/components/ui/app.py`

Purpose:
Gradio app builder (legacy/alternate UI path).
Important note:
Imports use `src.components...` (without `core`) so this file appears not part of current FastAPI runtime path.

---

## F) Services and Schemas

### `backend/src/services/sse.py`

Purpose:
Formats SSE message string: `event: ...` + JSON `data: ...`.

### `backend/src/services/answer_service.py`

Purpose:
Currently empty placeholder.

### `backend/src/services/ingest_service.py`

Purpose:
Currently empty placeholder.

### `backend/src/services/retriever_service.py`

Purpose:
Currently empty placeholder.

### `backend/src/schemas/rag.py`

Purpose:
Currently empty placeholder.

### `backend/src/schemas/runs.py`

Purpose:
Currently empty placeholder.

---

## 6. Interview-Ready Quick Explanations

### Explain FastAPI structure in 30 seconds

"`app.py` creates the FastAPI app and mounts modular routers. Each route file focuses on one domain: health, RAG operations, ask-streaming, and run-history. Dependencies like config, API clients, and retriever are centralized in `deps/container.py`."

### Explain ask flow in 45 seconds

"`POST /ask/stream` validates input and uses SSE for real-time updates. The `ask_runner` streams 3 model responses in parallel, optionally adds RAG context from indexed docs, then sends responses to a judge model. It persists the full run with question, answers, verdict, and metadata in JSONL."

### Explain RAG pipeline in 45 seconds

"Ingest scans docs, loads text by file type, chunks text, embeds chunks, and saves vectors plus metadata in `data/index`. Retrieval embeds the query, computes cosine similarity, and returns top-k chunks. Those chunks are converted to prompt context and citation/debug outputs."

## 7. Important Things to Mention Honestly in Interview

1. Some files are placeholders (`schemas/*`, several `services/*`).
2. Persistence is file-based (`jsonl`, `npy`, `json`) not DB-based.
3. `core/components/ui/app.py` appears legacy and may not be active in current FastAPI path.
4. Judge is local Ollama endpoint; production systems may need stronger fallback/monitoring.

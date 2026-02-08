from __future__ import annotations
from queue import Queue, Empty
import time, uuid

from src.core.utils.time import now_iso_utc
from src.core.utils.streaming import start_stream_thread, StreamEvent
from src.core.components.ui.status_helpers import status_for, fmt_model_out
from src.core.components.ui.judge_helpers import build_judge_messages, parse_judge_transcript
from src.core.pipeline.answerboard_pipeline import build_messages
from src.core.components.rag.citations import citations_markdown
from src.core.components.rag.prompt_builder import build_rag_context
from src.core.components.rag.debug import retrieved_debug_md

GLOBAL_TIMEOUT_S = 75

import re

def _parse_strict_choice(text: str):
    """
    Extracts:
      - chosen model name (ChatGPT|Claude|Gemini)
      - 2-3 sentence reason (string)
    Supports either:
      Chosen Model: X
      Reason: ...
    OR
      Chosen: X
      Reason: ...
    """
    t = (text or "").strip()

    m = re.search(r"(Chosen Model|Chosen)\s*:\s*(ChatGPT|Claude|Gemini)", t, re.IGNORECASE)
    chosen = m.group(2) if m else ""

    r = re.search(r"Reason\s*:\s*(.+)", t, re.IGNORECASE | re.DOTALL)
    reason = (r.group(1).strip() if r else "").strip()

    # Keep only first paragraph
    reason = re.split(r"\n{2,}", reason)[0].strip()

    # Normalize chosen casing
    if chosen:
        chosen = {"chatgpt": "ChatGPT", "claude": "Claude", "gemini": "Gemini"}[chosen.lower()]

    return chosen, reason


def _verdict_text(chosen: str, reason: str, chosen_answer: str) -> str:
    chosen = chosen or ""
    reason = (reason or "").strip() or "Selected based on overall clarity, correctness, and completeness."
    chosen_answer = chosen_answer or ""

    return (
        f"Chosen Model: {chosen}\n\n"
        f"Reason:\n{reason}\n\n"
        f"Chosen Answer:\n"
        f"{chosen_answer}"
    )


def truncate_question(q: str, max_chars: int = 1200) -> str:
    # Prevent very long prompts from blowing up token usage and latency.
    q = (q or "").strip()
    return q if len(q) <= max_chars else q[:max_chars] + "\n\n[TRUNCATED]"

def ask(cfg, api, store, retriever, question, rag_enabled, top_k, temperature, max_tokens, manual_context=None):
    """
    Main streaming generator used by the API route.
    It yields incremental UI updates until a final verdict and run_id are available.
    """

    models = list(cfg.api_models)
    question = truncate_question(question)

    # Return a friendly message for empty input instead of calling any model.
    if not question:
        yield "", "", "", "Ask something.", "No citations.", "No debug.", None
        return

    # RAG cannot run without an initialized retriever/index.
    if rag_enabled and not retriever:
        yield "", "", "", "⚠️ RAG enabled but index not loaded. Click **Ingest**.", "No citations.", "No debug.", None
        return

    # Pull top-k chunks only when RAG is enabled.
    hits = retriever.search(question, int(top_k)) if (rag_enabled and retriever) else []

    rag_ctx_vector = build_rag_context(hits) if hits else None

    # Manual context can be injected even when vector RAG is turned off.
    manual_ctx = (manual_context or "").strip()
    rag_ctx_manual = None
    if manual_ctx:
        rag_ctx_manual = f"User uploaded context (treat as authoritative for this run):\n\n{manual_ctx}"

    # Merge manual context and vector-retrieved context when both exist.
    rag_ctx = None
    if rag_ctx_vector and rag_ctx_manual:
        rag_ctx = rag_ctx_manual + "\n\n---\n\n" + rag_ctx_vector
    elif rag_ctx_manual:
        rag_ctx = rag_ctx_manual
    else:
        rag_ctx = rag_ctx_vector

    # Build metadata panels shown in UI.
    cites_md = citations_markdown(hits) if rag_enabled else "RAG disabled."
    debug_md = retrieved_debug_md(hits) if rag_enabled else "RAG disabled."

    # Make manual-context usage explicit in the UI.
    if manual_ctx:
        cites_md = (cites_md + "\n\n---\n\n" if cites_md else "") + "Using uploaded context (manual injection)."
        debug_md = (debug_md + "\n\n---\n\n" if debug_md else "") + f"Manual context chars: {len(manual_ctx)}"

    # Shared prompt sent to all answer models.
    messages = build_messages(cfg.system_prompt, question, rag_ctx)

    # Track each model output, latency, and completion state.
    texts, lat_ms = ["", "", ""], [None, None, None]
    started, done = [time.perf_counter()]*3, [False]*3
    name_to_idx = {models[i].name: i for i in range(3)}

    # Initial payload so the frontend can render "streaming" slots immediately.
    yield (f"{models[0].name} (streaming...)\n\n",
           f"{models[1].name} (streaming...)\n\n",
           f"{models[2].name} (streaming...)\n\n",
           "Waiting for all model streams...",
           cites_md,
           debug_md,
           None)

    # Queue receives token events from background streaming threads.
    q: Queue = Queue()

    def make_fn(m):
        # Wrap model call in a zero-arg function for thread helper.
        def _fn():
            return api.stream_chat(m.provider, m.model, messages, float(temperature), int(max_tokens))
        return _fn

    # Start one thread per model so all answers stream in parallel.
    global_start = time.perf_counter()
    for i, m in enumerate(models):
        started[i] = time.perf_counter()
        start_stream_thread(m.name, make_fn(m), q, timeout_s=60)

    # Keep listening until every model reports "done".
    while not all(done):
        # Hard stop to avoid hanging forever.
        if time.perf_counter() - global_start > GLOBAL_TIMEOUT_S:
            for i in range(3):
                if not done[i]:
                    done[i] = True
                    if not texts[i].strip():
                        texts[i] = f"[ERROR] {models[i].name} failed: global timeout"
                    lat_ms[i] = int((time.perf_counter() - started[i]) * 1000)
            break

        try:
            ev: StreamEvent = q.get(timeout=0.25)
        except Empty:
            continue

        # Ignore events that do not map to configured model names.
        idx = name_to_idx.get(ev.model_name)
        if idx is None:
            continue

        # Delta appends tokens, error appends failure details, done stamps latency.
        if ev.type == "delta":
            texts[idx] += ev.text
        elif ev.type == "error":
            msg = f"[ERROR] {ev.model_name} failed: {ev.text}"
            texts[idx] = texts[idx] + ("\n\n" + msg if texts[idx].strip() else msg)
        elif ev.type == "done":
            done[idx] = True
            lat_ms[idx] = int((time.perf_counter() - started[idx]) * 1000)

        def fmt(i):
            return fmt_model_out(models[i].name, status_for(i, done, texts), lat_ms[i], texts[i])

        # Stream partial UI updates while model outputs are still changing.
        yield fmt(0), fmt(1), fmt(2), "Judging...", cites_md, debug_md, None

    # Build persisted answer objects and keep only valid candidates for judging.
    answers, candidates = [], []
    for i, m in enumerate(models):
        answers.append({"model": m.name, "model_id": m.model, "provider": m.provider,
                        "answer": texts[i], "latency_ms": lat_ms[i] or 0})
        clean = (texts[i] or "").strip()
        if clean and "[ERROR]" not in clean:
            candidates.append((m.name, clean))

    raw_judge_output = ""
    if len(candidates) == 0:
        # No usable model response.
        chosen, rationale, final_answer = "", "All model calls failed.", "No answer available."
        verdict_text = _verdict_text(chosen, rationale, final_answer)

    elif len(candidates) == 1:
        # Only one usable response, so no comparison is needed.
        chosen, rationale, final_answer = candidates[0][0], "Only one valid answer; skipping judge.", candidates[0][1]
        verdict_text = _verdict_text(chosen, rationale, final_answer)

    else:
        # Judge compares multiple valid candidates and streams its own reasoning.
        yield fmt(0), fmt(1), fmt(2), "🧠 Judge is analyzing...\n\n", cites_md, debug_md, None
        judge_msgs = build_judge_messages(question, candidates)

        acc = ""
        try:
            # Judge output is intentionally short and structured.
            for tok in api.stream_chat("ollama", cfg.judge_model, judge_msgs, 0.0, 220):
                acc += tok
                # Show judge progress as tokens arrive.
                yield fmt(0), fmt(1), fmt(2), "🧠 Judge (streaming):\n\n" + acc, cites_md, debug_md, None
        except Exception as e:
            acc = f"[ERROR] Judge streaming failed: {e}"

        raw_judge_output = acc.strip()

        chosen, rationale, _ = parse_judge_transcript(raw_judge_output)

        # Fall back safely if judge output is malformed.
        if not chosen:
            chosen = candidates[0][0]
        if not rationale:
            rationale = "Judge output was incomplete/unstructured; defaulted to the first valid candidate."

        # Final answer is always the selected model's full answer text.
        chosen_answer = dict(candidates).get(chosen, candidates[0][1])
        final_answer = chosen_answer

        verdict_text = _verdict_text(chosen, rationale, final_answer)

    # Persist everything required to replay and audit this run later.
    run_id = str(uuid.uuid4())
    store.append({
        "run_id": run_id,
        "created_at": now_iso_utc(),
        "question": question,
        "answers": answers,
        "verdict": {"chosen_model": chosen, "rationale": rationale,
                    "final_answer": final_answer, "raw_judge_output": raw_judge_output},
        "citations_md": cites_md,
        "debug_md": debug_md,
        "meta": {"temperature": float(temperature), "rag_enabled": bool(rag_enabled),
                 "top_k": int(top_k), "judge_model": cfg.judge_model},
    })
    # Emit final completed payload with verdict and run id.
    yield fmt(0), fmt(1), fmt(2), verdict_text, cites_md, debug_md, run_id

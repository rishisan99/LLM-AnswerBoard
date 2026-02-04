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
    q = (q or "").strip()
    return q if len(q) <= max_chars else q[:max_chars] + "\n\n[TRUNCATED]"

def ask(cfg, api, store, retriever, question, rag_enabled, top_k, temperature, max_tokens, manual_context=None):

    models = list(cfg.api_models)
    question = truncate_question(question)

    if not question:
        yield "", "", "", "Ask something.", "No citations.", "No debug.", None
        return

    if rag_enabled and not retriever:
        yield "", "", "", "⚠️ RAG enabled but index not loaded. Click **Ingest**.", "No citations.", "No debug.", None
        return

    hits = retriever.search(question, int(top_k)) if (rag_enabled and retriever) else []

    rag_ctx_vector = build_rag_context(hits) if hits else None

    # ✅ Manual uploaded context is always allowed (even if rag_enabled=False)
    manual_ctx = (manual_context or "").strip()
    rag_ctx_manual = None
    if manual_ctx:
        rag_ctx_manual = f"User uploaded context (treat as authoritative for this run):\n\n{manual_ctx}"

    # ✅ Combine contexts
    rag_ctx = None
    if rag_ctx_vector and rag_ctx_manual:
        rag_ctx = rag_ctx_manual + "\n\n---\n\n" + rag_ctx_vector
    elif rag_ctx_manual:
        rag_ctx = rag_ctx_manual
    else:
        rag_ctx = rag_ctx_vector

    # ✅ Citations/debug messaging
    cites_md = citations_markdown(hits) if rag_enabled else "RAG disabled."
    debug_md = retrieved_debug_md(hits) if rag_enabled else "RAG disabled."

    if manual_ctx:
        cites_md = (cites_md + "\n\n---\n\n" if cites_md else "") + "Using uploaded context (manual injection)."
        debug_md = (debug_md + "\n\n---\n\n" if debug_md else "") + f"Manual context chars: {len(manual_ctx)}"

    messages = build_messages(cfg.system_prompt, question, rag_ctx)

    texts, lat_ms = ["", "", ""], [None, None, None]
    started, done = [time.perf_counter()]*3, [False]*3
    name_to_idx = {models[i].name: i for i in range(3)}

    yield (f"{models[0].name} (streaming...)\n\n",
           f"{models[1].name} (streaming...)\n\n",
           f"{models[2].name} (streaming...)\n\n",
           "Waiting for all model streams...",
           cites_md,
           debug_md,
           None)

    q: Queue = Queue()

    def make_fn(m):
        def _fn():
            return api.stream_chat(m.provider, m.model, messages, float(temperature), int(max_tokens))
        return _fn

    global_start = time.perf_counter()
    for i, m in enumerate(models):
        started[i] = time.perf_counter()
        start_stream_thread(m.name, make_fn(m), q, timeout_s=60)

    while not all(done):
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

        idx = name_to_idx.get(ev.model_name)
        if idx is None:
            continue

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

        yield fmt(0), fmt(1), fmt(2), "Judging...", cites_md, debug_md, None

    answers, candidates = [], []
    for i, m in enumerate(models):
        answers.append({"model": m.name, "model_id": m.model, "provider": m.provider,
                        "answer": texts[i], "latency_ms": lat_ms[i] or 0})
        clean = (texts[i] or "").strip()
        if clean and "[ERROR]" not in clean:
            candidates.append((m.name, clean))

    raw_judge_output = ""
    if len(candidates) == 0:
        chosen, rationale, final_answer = "", "All model calls failed.", "No answer available."
        verdict_text = _verdict_text(chosen, rationale, final_answer)

    elif len(candidates) == 1:
        chosen, rationale, final_answer = candidates[0][0], "Only one valid answer; skipping judge.", candidates[0][1]
        verdict_text = _verdict_text(chosen, rationale, final_answer)

    else:
        yield fmt(0), fmt(1), fmt(2), "🧠 Judge is analyzing...\n\n", cites_md, debug_md, None
        judge_msgs = build_judge_messages(question, candidates)

        acc = ""
        try:
            # Small max_tokens is enough because output is only 2 lines now
            for tok in api.stream_chat("ollama", cfg.judge_model, judge_msgs, 0.0, 220):
                acc += tok
                # stream judge progress (not final verdict yet)
                yield fmt(0), fmt(1), fmt(2), "🧠 Judge (streaming):\n\n" + acc, cites_md, debug_md, None
        except Exception as e:
            acc = f"[ERROR] Judge streaming failed: {e}"

        raw_judge_output = acc.strip()

        chosen, rationale, _ = parse_judge_transcript(raw_judge_output)

        # fallback if judge doesn't follow format
        if not chosen:
            chosen = candidates[0][0]
        if not rationale:
            rationale = "Judge output was incomplete/unstructured; defaulted to the first valid candidate."

        # ✅ Manual paste: always paste the chosen model's answer
        chosen_answer = dict(candidates).get(chosen, candidates[0][1])
        final_answer = chosen_answer

        verdict_text = _verdict_text(chosen, rationale, final_answer)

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
    yield fmt(0), fmt(1), fmt(2), verdict_text, cites_md, debug_md, run_id

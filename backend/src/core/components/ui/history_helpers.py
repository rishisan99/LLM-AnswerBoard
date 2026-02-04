# src/components/ui/history_helpers.py

import gradio as gr

def history_choices(store, max_history: int):
    runs = store.list_last(max_history)
    return [(f"{r['created_at']} | {r['question'][:60]}", r["run_id"]) for r in runs]

def load_run(store, run_id: str):
    if not run_id:
        return "", "", "", "", "", ""
    r = store.get_by_id(run_id)
    if not r:
        return "", "", "", "", "", ""
    a0, a1, a2 = r["answers"]
    v = r.get("verdict", {}) or {}
    cites = r.get("citations_md", "No citations.")
    return (
        f"{a0['model']} ({a0['latency_ms']} ms)\n\n{a0['answer']}",
        f"{a1['model']} ({a1['latency_ms']} ms)\n\n{a1['answer']}",
        f"{a2['model']} ({a2['latency_ms']} ms)\n\n{a2['answer']}",
        (v.get("raw_judge_output", "") or "").strip(),
        r.get("question", ""),
        cites,
    )

def history_update(store, max_history: int, run_id: str | None):
    return gr.update(choices=history_choices(store, max_history), value=run_id)

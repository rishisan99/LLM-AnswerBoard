# src/core/components/llm/judge.py

def judge_best(api, judge_model: str, question: str, a: str, b: str, c: str) -> str:
    # Minimal deterministic baseline (replace with LLM judge later).
    # Picks longest non-empty answer; avoids empty outputs.
    cand = [("A", a.strip()), ("B", b.strip()), ("C", c.strip())]
    cand = [x for x in cand if x[1]]
    if not cand:
        return "No valid answers to judge."
    best = max(cand, key=lambda x: len(x[1]))
    return f"Winner: {best[0]} (heuristic)."

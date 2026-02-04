# src/core/components/ui/judge_helpers.py

JUDGE_SYSTEM = (
    "You are a strict judge. Compare the answers and pick the best.\n"
    "You MUST output ONLY the following two lines, no extra text:\n"
    "Chosen Model: <ChatGPT|Claude|Gemini>\n"
    "Reason: <2-3 sentences, main key reason>\n"
)

def build_judge_messages(question: str, candidates: list[tuple[str, str]]):
    block = ""
    for model_name, ans in candidates:
        block += f"\n---\nMODEL: {model_name}\nANSWER:\n{ans}\n"
    user = (
        f"Question:\n{question}\n\n"
        f"Model Answers:\n{block}\n\n"
        "Reminder: output ONLY:\n"
        "Chosen Model: <ChatGPT|Claude|Gemini>\n"
        "Reason: <2-3 sentences>\n"
    )
    return [
        {"role": "system", "content": JUDGE_SYSTEM},
        {"role": "user", "content": user},
    ]

def parse_judge_transcript(txt: str):
    """
    Parses ONLY:
      Chosen Model: X
      Reason: ...
    Returns (chosen, reason, final_answer="") because we will paste final answer ourselves.
    """
    chosen = ""
    reason = ""

    for line in (txt or "").splitlines():
        s = line.strip()
        if s.lower().startswith("chosen model:"):
            chosen = s.split(":", 1)[1].strip()
        elif s.lower().startswith("reason:"):
            reason = s.split(":", 1)[1].strip()

    # normalize chosen casing
    if chosen:
        m = chosen.lower()
        if m == "chatgpt": chosen = "ChatGPT"
        elif m == "claude": chosen = "Claude"
        elif m == "gemini": chosen = "Gemini"

    return chosen, reason, ""

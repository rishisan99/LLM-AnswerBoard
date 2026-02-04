# src/components/ui/status_helpers.py

def badge_streaming() -> str: return "🟢 streaming"
def badge_partial() -> str: return "🟡 partial"
def badge_failed() -> str: return "🔴 failed"

def status_for(i: int, done: list[bool], texts: list[str]) -> str:
    t = (texts[i] or "").strip()
    is_done = done[i]
    has_error = "[ERROR]" in t
    has_content = len(t.replace("[ERROR]", "").strip()) > 0
    if not is_done:
        return badge_streaming()
    if has_error and not has_content:
        return badge_failed()
    if has_error and has_content:
        return badge_partial()
    return "✅ done"

def fmt_model_out(name: str, badge: str, lat_ms, text: str) -> str:
    lm = f"{lat_ms} ms" if lat_ms is not None else "..."
    return f"{name} | {badge} | {lm}\n\n{text}"

from src.core.entity.config_entity import RetrievedChunk

def retrieved_debug_md(hits: list[RetrievedChunk]) -> str:
    if not hits:
        return "No retrieved chunks."
    lines = ["### Retrieved chunks (debug)"]
    for i, h in enumerate(hits, start=1):
        c = h.chunk
        loc = f"{c.source}" + (f" p.{c.page}" if c.page else "")
        snip = (c.text or "").strip().replace("\n", " ")
        snip = snip[:250] + ("..." if len(snip) > 250 else "")
        lines.append(f"**{i}.** score={h.score:.4f} — {loc}\n\n{snip}")
    return "\n\n".join(lines)

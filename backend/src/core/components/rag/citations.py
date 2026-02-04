# src/core/components/rag/citations.py

from src.core.entity.config_entity import RetrievedChunk

def citations_markdown(hits: list[RetrievedChunk]) -> str:
    if not hits:
        return "No citations."
    lines = ["### Citations"]
    for i,h in enumerate(hits, start=1):
        c = h.chunk
        loc = f"{c.source}" + (f" p.{c.page}" if c.page else "")
        snippet = (c.text or "").strip().replace("\n"," ")
        snippet = snippet[:200] + ("..." if len(snippet)>200 else "")
        lines.append(f"**[{i}]** {loc}  \n{snippet}")
    return "\n\n".join(lines)

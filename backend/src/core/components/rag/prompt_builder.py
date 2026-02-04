# src/core/components/rag/prompt_builder.py

from src.core.entity.config_entity import RetrievedChunk

def build_rag_context(hits: list[RetrievedChunk]) -> str:
    blocks = []
    for i,h in enumerate(hits, start=1):
        c = h.chunk
        loc = f"{c.source}" + (f" p.{c.page}" if c.page else "")
        blocks.append(f"[{i}] {loc}\n{c.text}")
    return "\n\n".join(blocks)

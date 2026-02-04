# src/core/components/ingest/chunker.py

from src.core.entity.config_entity import Chunk

def chunk_text(ch: Chunk, size: int, overlap: int) -> list[Chunk]:
    t = (ch.text or "").strip()
    if not t:
        return []
    out, i, n = [], 0, len(t)
    cid = 0
    while i < n:
        j = min(n, i + size)
        out.append(Chunk(text=t[i:j], source=ch.source, page=ch.page, chunk_id=f"{ch.source}:{ch.page}:{cid}"))
        cid += 1
        i = j - overlap
        if i < 0: i = 0
        if j == n: break
    return out

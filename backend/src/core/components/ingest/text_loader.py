# src/core/components/ingest/text_loader.py

from pathlib import Path
from src.core.entity.config_entity import Chunk

def load_txt(path: str) -> list[Chunk]:
    p = Path(path)
    txt = p.read_text(encoding="utf-8", errors="ignore")
    return [Chunk(text=txt, source=p.name, page=None)]

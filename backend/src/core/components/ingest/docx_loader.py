# src/core/components/ingest/docx_loader.py

from pathlib import Path
from src.core.entity.config_entity import Chunk

def load_docx(path: str) -> list[Chunk]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"docx file not found: {p}")

    try:
        from docx import Document
        doc = Document(str(p))
    except Exception as e:
        raise RuntimeError(f"Invalid docx or unreadable file: {p.name}") from e

    txt = "\n".join(para.text for para in doc.paragraphs if para.text.strip())
    return [Chunk(text=txt, source=p.name, page=None)]

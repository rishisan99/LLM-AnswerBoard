# src/core/components/ingest/pdf_loader.py

from pathlib import Path
from src.core.entity.config_entity import Chunk
import pypdf

def load_pdf(path: str) -> list[Chunk]:
    p = Path(path)
    r = pypdf.PdfReader(str(p))
    out = []
    for i, page in enumerate(r.pages):
        out.append(Chunk(text=page.extract_text() or "", source=p.name, page=i+1))
    return out

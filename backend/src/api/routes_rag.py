from __future__ import annotations

import shutil
from pathlib import Path
from typing import List

from fastapi import APIRouter, File, UploadFile
from pydantic import BaseModel

from src.deps.container import cfg, api, refresh_retriever
from src.core.components.ui.index_controls import index_status_md
from src.core.pipeline.ingest_pipeline import ingest
from src.deps import container


router = APIRouter()

# Save uploads into backend/data/docs by default
DOCS_DIR = Path(cfg.data_dir) / "docs"  # cfg.data_dir should be backend/data
DOCS_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXT = {".pdf", ".txt", ".docx"}


from src.core.components.ui.index_controls import index_status_payload

@router.get("/status")
def status():
    return index_status_payload(cfg)


@router.post("/upload")
async def upload(files: List[UploadFile] = File(...)):
    saved = []
    skipped = []
    for f in files:
        name = f.filename or "upload"
        ext = Path(name).suffix.lower()

        if ext not in ALLOWED_EXT:
            skipped.append({"file": name, "reason": "unsupported extension"})
            continue

        out_path = DOCS_DIR / name

        # stream copy to disk
        with out_path.open("wb") as w:
            await f.seek(0)
            shutil.copyfileobj(f.file, w)

        saved.append(str(out_path))

    return {"ok": True, "saved": saved, "skipped": skipped, "docs_dir": str(DOCS_DIR)}


class IngestIn(BaseModel):
    force: bool = False


@router.post("/ingest")
def do_ingest(inp: IngestIn):
    out = ingest(cfg, api, force=inp.force)
    refresh_retriever()
    return out

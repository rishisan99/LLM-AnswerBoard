# src/deps/container.py

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from src.core.config.configuration import load_config, bootstrap
from src.core.components.llm.api_clients import APIClients
from src.core.utils.run_store import RunStore
from src.core.pipeline.rag_pipeline import build_retriever
from src.core.utils.paths import exists


cfg = load_config()
bootstrap(cfg)

api = APIClients()
store = RunStore("data/runs.jsonl")
retriever = None


def refresh_retriever():
    global retriever
    vp = f"{cfg.rag.index_dir}/vecs.npy"
    mp = f"{cfg.rag.index_dir}/meta.json"
    retriever = build_retriever(api, cfg) if (exists(vp) and exists(mp)) else None


def get_retriever():
    return retriever


# -------------------------
# Auto-ingest "only if needed"
# -------------------------

def _docs_manifest(docs_dir: str) -> Dict[str, Any]:
    """
    A stable fingerprint of docs folder: relative path + file size + mtime.
    """
    p = Path(docs_dir)
    items = []
    if not p.exists():
        return {"items": []}

    for f in sorted(p.rglob("*")):
        if f.is_file():
            st = f.stat()
            items.append(
                {
                    "path": str(f.relative_to(p)).replace("\\", "/"),
                    "size": int(st.st_size),
                    "mtime": int(st.st_mtime),
                }
            )
    return {"items": items}


def _manifest_path() -> Path:
    return Path(cfg.rag.index_dir) / "docs_manifest.json"


def _read_manifest() -> Dict[str, Any]:
    mp = _manifest_path()
    if not mp.exists():
        return {"items": []}
    try:
        return json.loads(mp.read_text(encoding="utf-8"))
    except Exception:
        return {"items": []}


def _write_manifest(m: Dict[str, Any]) -> None:
    Path(cfg.rag.index_dir).mkdir(parents=True, exist_ok=True)
    _manifest_path().write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")


def _index_ready() -> bool:
    vp = f"{cfg.rag.index_dir}/vecs.npy"
    mp = f"{cfg.rag.index_dir}/meta.json"
    return exists(vp) and exists(mp)


def ensure_index_up_to_date() -> bool:
    """
    Runs ingest(force=True) on startup ONLY if:
      - index is missing, OR
      - docs folder changed since last ingest (manifest differs)
    Returns True if ingest was triggered, else False.
    """
    docs_dir = cfg.rag.data_dir  # ✅ use your config (already used by ingest pipeline)
    new_m = _docs_manifest(docs_dir)
    old_m = _read_manifest()

    need_ingest = (not _index_ready()) or (new_m != old_m)

    if need_ingest:
        from src.core.pipeline.ingest_pipeline import ingest

        ingest(cfg, api, force=True)     # ✅ rebuild when docs changed
        refresh_retriever()              # ✅ load retriever after rebuild
        _write_manifest(new_m)           # ✅ persist fingerprint
        return True

    return False

def index_status_message() -> str:
    # index ready?
    vp = f"{cfg.rag.index_dir}/vecs.npy"
    mp = f"{cfg.rag.index_dir}/meta.json"
    ready = exists(vp) and exists(mp)

    if not ready:
        return "⚠️ Index not found. Click Ingest or restart server with docs."

    # docs changed since last ingest?
    docs_dir = cfg.rag.data_dir
    new_m = _docs_manifest(docs_dir)
    old_m = _read_manifest()

    if new_m != old_m:
        return "⚠️ Docs changed since last ingest. Rebuild index recommended."

    return "✅ Index up-to-date."

# Initial load for running server
refresh_retriever()

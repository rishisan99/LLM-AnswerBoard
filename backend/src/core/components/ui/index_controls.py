# src/core/components/ui/index_controls.py
from __future__ import annotations

from src.core.pipeline.ingest_pipeline import ingest
from src.core.pipeline.rag_pipeline import build_retriever
from src.core.components.vectorstore.versioning import is_compatible
from src.core.utils.paths import exists, ensure_dirs

import hashlib
import json
import os
from dataclasses import asdict
from datetime import datetime
from typing import Any, Dict, List, Tuple

def _state_path(cfg) -> str:
    # ✅ store state next to vecs.npy/meta.json
    return os.path.join(cfg.rag.index_dir, "index_state.json")


def docs_fingerprint(cfg) -> str:
    """
    Fingerprint the SAME folder that ingest reads: cfg.rag.data_dir.
    Uses relpath + size + mtime_ns, so any add/edit/delete flips fingerprint.
    """
    docs_dir = cfg.rag.data_dir  # ✅ must match ingest_pipeline.py
    if not os.path.isdir(docs_dir):
        return "NO_DOCS_DIR"

    items: List[Tuple[str, int, int]] = []
    for root, _, files in os.walk(docs_dir):
        for fn in files:
            p = os.path.join(root, fn)
            try:
                st = os.stat(p)
            except OSError:
                continue
            rel = os.path.relpath(p, docs_dir).replace("\\", "/")
            items.append((rel, int(st.st_size), int(st.st_mtime_ns)))

    items.sort(key=lambda x: x[0])

    h = hashlib.sha1()
    for rel, size, mtime_ns in items:
        h.update(rel.encode("utf-8"))
        h.update(b"|")
        h.update(str(size).encode("utf-8"))
        h.update(b"|")
        h.update(str(mtime_ns).encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def load_index_state(cfg) -> Dict[str, Any] | None:
    sp = _state_path(cfg)
    if not exists(sp):
        return None
    try:
        with open(sp, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def save_index_state(cfg, *, fingerprint: str) -> None:
    ensure_dirs(cfg.rag.index_dir)
    payload = {
        "fingerprint": fingerprint,
        "saved_at": datetime.utcnow().isoformat() + "Z",
        "data_dir": cfg.rag.data_dir,
        "index_dir": cfg.rag.index_dir,
    }
    with open(_state_path(cfg), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def index_status_md(cfg) -> str:
    vp = os.path.join(cfg.rag.index_dir, "vecs.npy")
    mp = os.path.join(cfg.rag.index_dir, "meta.json")

    if not (exists(vp) and exists(mp)):
        return "⚠️ Index missing. Click **Ingest docs → build index**."

    cur_fp = docs_fingerprint(cfg)
    st = load_index_state(cfg)

    if not st or not st.get("fingerprint"):
        return "⚠️ Index exists but state missing. Rebuild index recommended."

    if st["fingerprint"] != cur_fp:
        return "⚠️ Docs changed since last ingest. Rebuild index recommended."

    return "✅ Index loaded (data/index) — ok"

def index_status_payload(cfg):
    vp = os.path.join(cfg.rag.index_dir, "vecs.npy")
    mp = os.path.join(cfg.rag.index_dir, "meta.json")

    cur_fp = docs_fingerprint(cfg)
    st = load_index_state(cfg) or {}
    saved_fp = st.get("fingerprint")

    if not (exists(vp) and exists(mp)):
        return {
            "ok": False,
            "message": "⚠️ Index missing. Click **Ingest docs → build index**.",
            "current_fp": cur_fp,
            "saved_fp": saved_fp,
            "data_dir": cfg.rag.data_dir,
            "index_dir": cfg.rag.index_dir,
        }

    if not saved_fp:
        return {
            "ok": False,
            "message": "⚠️ Index exists but state missing. Rebuild index recommended.",
            "current_fp": cur_fp,
            "saved_fp": saved_fp,
            "data_dir": cfg.rag.data_dir,
            "index_dir": cfg.rag.index_dir,
        }

    if saved_fp != cur_fp:
        return {
            "ok": False,
            "message": "⚠️ Docs changed since last ingest. Rebuild index recommended.",
            "current_fp": cur_fp,
            "saved_fp": saved_fp,
            "data_dir": cfg.rag.data_dir,
            "index_dir": cfg.rag.index_dir,
        }

    return {
        "ok": True,
        "message": "✅ Index loaded (data/index) — ok",
        "current_fp": cur_fp,
        "saved_fp": saved_fp,
        "data_dir": cfg.rag.data_dir,
        "index_dir": cfg.rag.index_dir,
    }


def ingest_build(cfg, api, force: bool):
    out = ingest(cfg, api, force=bool(force))
    if out.get("skipped"):
        return f"ℹ️ Ingest skipped: {out.get('reason', 'no changes')}"
    return f"✅ Ingest complete — chunks: {out.get('n_chunks')} dim: {out.get('dim')}"

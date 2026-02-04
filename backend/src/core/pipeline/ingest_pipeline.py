import os
import numpy as np
from src.core.components.ingest.pdf_loader import load_pdf
from src.core.components.ingest.text_loader import load_txt
from src.core.components.ingest.chunker import chunk_text
from src.core.components.ingest.file_hash import sha256_file, sha256_text
from src.core.components.ingest.jsonio import read_json, write_json
from src.core.components.ingest.emb_cache import load_cache, save_cache, vec_from_cache, put_vec
from src.core.components.embeddings.embedder import OpenAIEmbedder
from src.core.components.vectorstore.store import VectorStore
from src.core.components.vectorstore.versioning import build_manifest, is_compatible

def ingest(cfg, api, force: bool = False):
    rag = cfg.rag
    os.makedirs(rag.index_dir, exist_ok=True)

    fm_path = f"{rag.index_dir}/file_manifest.json"
    cache_path = f"{rag.index_dir}/emb_cache.json"

    files = [fn for fn in os.listdir(rag.data_dir)]
    cur_fm = {fn: sha256_file(os.path.join(rag.data_dir, fn)) for fn in files}

    store = VectorStore(rag.index_dir)
    prev_fm = read_json(fm_path, {})
    if os.path.exists(f"{rag.index_dir}/vecs.npy") and not force:
        try:
            store.load()
            ok, _ = is_compatible(cfg, store.manifest)
            if ok and prev_fm == cur_fm:
                # ✅ Module import avoids circular + local name issues
                import src.core.components.ui.index_controls as ic
                ic.save_index_state(cfg, fingerprint=ic.docs_fingerprint(cfg))
                return {"skipped": True, "reason": "no changes"}

        except Exception:
            pass

    chunks = []
    for fn in files:
        p = os.path.join(rag.data_dir, fn)
        ext = fn.lower().rsplit(".", 1)[-1]
        try:
            if ext == "pdf": docs = load_pdf(p)
            elif ext == "txt": docs = load_txt(p)
            elif ext == "docx":
                from src.core.components.ingest.docx_loader import load_docx
                docs = load_docx(p)
            else: continue
        except Exception as e:
            print(f"[WARN] Skipping {fn}: {e}")
            continue
        for d in docs:
            chunks.extend(chunk_text(d, rag.chunk_size, rag.chunk_overlap))

    if not chunks:
        raise ValueError("No ingestible documents found.")

    cache = load_cache(cache_path)
    keys = [sha256_text(c.text) for c in chunks]

    vecs = []
    to_embed_idx, to_embed_texts = [], []
    for i, k in enumerate(keys):
        v = vec_from_cache(cache, k)
        if v is None:
            to_embed_idx.append(i); to_embed_texts.append(chunks[i].text)
        vecs.append(v)

    if to_embed_texts:
        emb = OpenAIEmbedder(api, rag.embedding_model, rag.embedding_dimensions)
        new_vecs = emb.embed(to_embed_texts)
        for j, i in enumerate(to_embed_idx):
            v = new_vecs[j]
            put_vec(cache, keys[i], v)
            vecs[i] = v

    mat = np.vstack([v.reshape(1, -1) for v in vecs]).astype("float32")
    store.vecs, store.meta = None, []
    store.upsert(mat, chunks)
    store.manifest = build_manifest(cfg, len(chunks), mat.shape[1])
    store.save()
    write_json(fm_path, cur_fm)
    save_cache(cache_path, cache)
    
    # ✅ NEW: record "docs snapshot" that this index corresponds to
    import src.core.components.ui.index_controls as ic
    ic.save_index_state(cfg, fingerprint=ic.docs_fingerprint(cfg))

    return {"skipped": False, "n_chunks": len(chunks), "dim": int(mat.shape[1])}
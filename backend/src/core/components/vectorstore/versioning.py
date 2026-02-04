import os, json

INDEX_VERSION = 1

def build_manifest(cfg, n_chunks: int, dim: int) -> dict:
    return {
        "index_version": INDEX_VERSION,
        "embedding_model": cfg.rag.embedding_model,
        "embedding_dimensions": dim,
        "chunk_size": cfg.rag.chunk_size,
        "chunk_overlap": cfg.rag.chunk_overlap,
        "n_chunks": n_chunks,
    }

def is_compatible(cfg, manifest: dict) -> tuple[bool, str]:
    if not manifest:
        return False, "missing manifest.json"
    if manifest.get("index_version") != INDEX_VERSION:
        return False, "index_version mismatch"
    if manifest.get("embedding_model") != cfg.rag.embedding_model:
        return False, "embedding_model mismatch"
    if manifest.get("chunk_size") != cfg.rag.chunk_size or manifest.get("chunk_overlap") != cfg.rag.chunk_overlap:
        return False, "chunk params mismatch"
    return True, "ok"

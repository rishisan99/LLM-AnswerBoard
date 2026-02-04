from __future__ import annotations
import numpy as np
from src.core.components.ingest.jsonio import read_json, write_json

def load_cache(path: str) -> dict[str, list[float]]:
    return read_json(path, {})

def save_cache(path: str, cache: dict[str, list[float]]) -> None:
    write_json(path, cache)

def vec_from_cache(cache: dict, key: str):
    v = cache.get(key)
    return np.array(v, dtype="float32") if v is not None else None

def put_vec(cache: dict, key: str, vec: np.ndarray) -> None:
    cache[key] = vec.astype("float32").tolist()

# src/core/utils/paths.py

import os

def ensure_dirs(*dirs: str) -> None:
    for d in dirs:
        os.makedirs(d, exist_ok=True)

def exists(path: str) -> bool:
    return os.path.exists(path)

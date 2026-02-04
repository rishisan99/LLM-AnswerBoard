# src/core/components/vectorstore/store.py

import os, json, numpy as np
from src.core.entity.config_entity import Chunk

class VectorStore:
    def __init__(self, index_dir: str):
        self.index_dir = index_dir
        self.vecs = None
        self.meta = []
        self.manifest = {}

    def save(self):
        os.makedirs(self.index_dir, exist_ok=True)
        np.save(f"{self.index_dir}/vecs.npy", self.vecs)
        json.dump(self.meta, open(f"{self.index_dir}/meta.json","w",encoding="utf-8"))
        json.dump(self.manifest, open(f"{self.index_dir}/manifest.json","w",encoding="utf-8"))

    def load(self):
        self.vecs = np.load(f"{self.index_dir}/vecs.npy")
        self.meta = json.load(open(f"{self.index_dir}/meta.json","r",encoding="utf-8"))
        mf = f"{self.index_dir}/manifest.json"
        self.manifest = json.load(open(mf,"r",encoding="utf-8")) if os.path.exists(mf) else {}

    def upsert(self, vecs: np.ndarray, chunks: list[Chunk]):
        self.vecs = vecs if self.vecs is None else np.vstack([self.vecs, vecs])
        self.meta += [c.__dict__ for c in chunks]

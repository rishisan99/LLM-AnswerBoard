# src/core/components/retrieval/retriever.py

import numpy as np
from src.core.entity.config_entity import RetrievedChunk, Chunk

def _cos(a,b): return float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9))

class Retriever:
    def __init__(self, store, embedder):
        self.store, self.embedder = store, embedder

    def search(self, query: str, top_k: int) -> list[RetrievedChunk]:
        qv = self.embedder.embed([query])[0]
        scores = [ _cos(qv, v) for v in self.store.vecs ]
        idx = np.argsort(scores)[::-1][:top_k]
        out = []
        for i in idx:
            c = Chunk(**self.store.meta[int(i)])
            out.append(RetrievedChunk(chunk=c, score=float(scores[int(i)])))
        return out

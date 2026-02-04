# src/core/components/embeddings/embedder.py

from __future__ import annotations
from typing import List
import numpy as np
from src.core.logging.logger import get_logger

log = get_logger("embedder")

class OpenAIEmbedder:
    def __init__(self, api, model: str, dimensions: int | None = None):
        self.api = api
        self.model = model
        self.dimensions = dimensions

    def embed(self, texts: List[str]) -> np.ndarray:
        texts = [t if (t and t.strip()) else " " for t in texts]
        client = self.api.clients["openai"]
        kwargs = {"model": self.model, "input": texts}
        if self.dimensions:
            kwargs["dimensions"] = int(self.dimensions)
        resp = client.embeddings.create(**kwargs)
        vecs = [d.embedding for d in resp.data]
        arr = np.array(vecs, dtype="float32")
        log.info(f"embed openai n={len(texts)} dim={arr.shape[1]}")
        return arr

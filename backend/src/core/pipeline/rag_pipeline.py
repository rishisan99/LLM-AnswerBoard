# src/core/pipeline/rag_pipeline.py

from src.core.components.embeddings.embedder import OpenAIEmbedder
from src.core.components.vectorstore.store import VectorStore
from src.core.components.retrieval.retriever import Retriever

def build_retriever(api, cfg):
    store = VectorStore(cfg.rag.index_dir)
    store.load()
    emb = OpenAIEmbedder(api, cfg.rag.embedding_model, cfg.rag.embedding_dimensions)
    return Retriever(store, emb)

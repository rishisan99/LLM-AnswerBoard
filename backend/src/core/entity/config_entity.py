# src/core/entity/config_entity.py

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional, Dict, Any

@dataclass
class ModelSpec:
    name: str
    provider: str
    model: str

@dataclass
class Chunk:
    text: str
    source: str
    page: Optional[int] = None
    chunk_id: Optional[str] = None

@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float

@dataclass
class RAGConfig:
    enabled: bool = False
    top_k: int = 5
    chunk_size: int = 800
    chunk_overlap: int = 120
    index_dir: str = "data/index"
    data_dir: str = "data/docs"
    embedding_provider: str = "openai"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int | None = None  # optional; OpenAI supports truncation


@dataclass
class AppConfig:
    system_prompt: str
    default_temperature: float
    default_max_tokens: int
    api_models: List[ModelSpec]
    judge_model: str
    rag: RAGConfig
    data_dir: str
    max_history: int = 20

from dataclasses import dataclass
from typing import Dict, List, Optional, Protocol

@dataclass
class LLMResponse:
    text: str
    model: str
    usage: Optional[Dict] = None

class LLMChatClient(Protocol):
    def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 512,
    ) -> LLMResponse: ...

# src/core/pipeline/answerboard_pipeline.py

from typing import Optional
from src.core.components.rag.prompt_builder import build_rag_context
from src.core.constants.constants import RAG_INSTRUCTIONS

def build_messages(system_prompt: str, question: str, rag_context: Optional[str]) -> list[dict]:
    if rag_context:
        q = f"{question}\n\n{RAG_INSTRUCTIONS}\n\nSOURCES:\n{rag_context}"
    else:
        q = question
    return [{"role": "system", "content": system_prompt}, {"role": "user", "content": q}]

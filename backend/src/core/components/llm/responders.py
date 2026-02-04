# src/core/components/llm/responders.py

from typing import Iterator
from src.core.entity.config_entity import ModelSpec
from src.core.logging.logger import get_logger

log = get_logger("responders")

def stream_answer(api, spec: ModelSpec, messages, temperature: float, max_tokens: int) -> Iterator[str]:
    log.info(f"stream_answer provider={spec.provider} model={spec.model}")
    yield from api.stream_chat(
        provider=spec.provider,
        model=spec.model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )

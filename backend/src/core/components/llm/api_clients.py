# src/core/components/llm/api_clients.py

# add to imports
import os
from openai import OpenAI
from dotenv import load_dotenv
from src.core.entity.config_entity import LLMResponse

from src.core.logging.logger import get_logger
log = get_logger("api_clients")

load_dotenv(override=True)

class APIClients:
    def __init__(self):
        self.clients = {
            "openai": OpenAI(api_key=os.getenv("OPENAI_API_KEY")),
            "anthropic": OpenAI(
                api_key=os.getenv("ANTHROPIC_API_KEY"),
                base_url="https://api.anthropic.com/v1/",
            ),
            "gemini": OpenAI(
                api_key=os.getenv("GOOGLE_API_KEY"),
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            ),
            # ✅ Ollama OpenAI-compatible endpoint
            "ollama": OpenAI(
                api_key="ollama",                  # any non-empty string works
                base_url="http://localhost:11434/v1",
            ),
        }

    def chat(self, provider, model, messages, temperature, max_tokens):
        log.info(f"API chat provider={provider} model={model}")
        client = self.clients[provider]
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return LLMResponse(
            text=resp.choices[0].message.content or "",
            model=model,
            usage=getattr(resp, "usage", None),
        )

    def stream_chat(self, provider, model, messages, temperature, max_tokens):
        log.info(f"API stream provider={provider} model={model}")
        client = self.clients[provider]
        stream = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta
            text = getattr(delta, "content", None) or ""
            if text:
                yield text

# src/core/config/configuration.py

from src.core.entity.config_entity import AppConfig, ModelSpec, RAGConfig
from src.core.utils.paths import ensure_dirs

def load_config() -> AppConfig:
    return AppConfig(
        system_prompt="You are helpful.",
        default_temperature=0.2,
        default_max_tokens=700,
        api_models=[
            ModelSpec("ChatGPT", "openai", "gpt-4.1-mini"),
            ModelSpec("Claude", "anthropic", "claude-sonnet-4-5"),
            ModelSpec("Gemini", "gemini", "gemini-2.0-flash"),
        ],
        judge_model="llama3.2:latest",
        rag=RAGConfig(enabled=False),
        max_history=20,
        data_dir = "data"
    )

def bootstrap(cfg: AppConfig) -> None:
    ensure_dirs("logs", cfg.rag.data_dir, cfg.rag.index_dir)

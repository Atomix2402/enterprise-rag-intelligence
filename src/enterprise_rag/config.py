from pathlib import Path
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM — no OpenAI required; Ollama (free/local) or built-in template mode
    llm_provider: Literal["auto", "ollama", "openai", "template"] = "auto"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"

    embedding_model: str = "BAAI/bge-small-en-v1.5"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    chroma_persist_dir: Path = Path("./storage/chroma")
    data_dir: Path = Path("./data/synthetic")
    policies_dir: Path = Path("./data/policies")
    users_dir: Path = Path("./data/users")
    log_level: str = "INFO"

    chunk_size: int = 512
    chunk_overlap: int = 64
    top_k_retrieve: int = 24
    top_k_rerank: int = 8
    hybrid_alpha: float = 0.55
    min_confidence: float = 0.35
    collection_name: str = "enterprise_knowledge"


@lru_cache
def get_settings() -> Settings:
    return Settings()

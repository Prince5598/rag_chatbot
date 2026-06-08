"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Groq
    groq_api_key: str
    groq_model: str = "llama-3.3-70b-versatile"  # Free tier, 800 tok/s
    groq_max_tokens: int = 1024
    groq_temperature: float = 0.2

    # App
    app_env: str = "development"
    log_level: str = "info"

    # Vector DB
    chroma_persist_dir: str = "./chroma_db"

    # Chunking
    chunk_size: int = 500      # Target tokens per chunk
    chunk_overlap: int = 50    # Token overlap
    top_k_retrieve: int = 10   # Initial retrieval
    top_k_rerank: int = 5      # After reranking


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
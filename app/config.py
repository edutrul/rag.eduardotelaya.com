"""Application settings, read from environment variables or a local .env file."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

# LangSmith reads these variables directly from the environment.
os.environ.setdefault("LANGSMITH_PROJECT", "rag")
os.environ.setdefault(
    "LANGSMITH_TRACING", "true" if os.getenv("LANGSMITH_API_KEY") else "false"
)


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv(
        "DATABASE_URL", "postgresql://rag:rag_local@localhost:55433/rag"
    )
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    llm_model: str = os.getenv("LLM_MODEL", "qwen3:8b")
    llm_context: int = int(os.getenv("LLM_CONTEXT", "16384"))
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "qwen3-embedding:0.6b")
    blog_origin: str = os.getenv("BLOG_ORIGIN", "https://eduardotelaya.com")
    answers_per_minute: int = int(os.getenv("ANSWERS_PER_MINUTE", "30"))
    # The online demo runs a much smaller model, so it needs shorter prompts and fewer modes.
    traditional_only: bool = os.getenv("TRADITIONAL_ONLY", "false") == "true"
    sources_per_answer: int = int(os.getenv("SOURCES_PER_ANSWER", "5"))
    max_answer_tokens: int = int(os.getenv("MAX_ANSWER_TOKENS", "-1"))  # -1 means no limit.
    cached_answers: int = int(os.getenv("CACHED_ANSWERS", "0"))
    ui_language: str = os.getenv("UI_LANGUAGE", "es")


settings = Settings()

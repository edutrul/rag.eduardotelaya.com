"""The Qwen chat model, served by Ollama."""

from langchain_ollama import ChatOllama

from app.config import settings

llm = ChatOllama(
    model=settings.llm_model,
    base_url=settings.ollama_url,
    temperature=0,
    reasoning=False,  # Skip Qwen's thinking phase to keep answers fast.
    num_ctx=8192,
)

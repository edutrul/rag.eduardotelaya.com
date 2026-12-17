"""The Qwen chat and embedding models, served by Ollama."""

from langchain_ollama import ChatOllama, OllamaEmbeddings

from app.config import settings

llm = ChatOllama(
    model=settings.llm_model,
    base_url=settings.ollama_url,
    temperature=0,
    reasoning=False,  # Skip Qwen's thinking phase to keep answers fast.
    num_ctx=settings.llm_context,
    num_predict=settings.max_answer_tokens,
)

embeddings = OllamaEmbeddings(model=settings.embedding_model, base_url=settings.ollama_url)

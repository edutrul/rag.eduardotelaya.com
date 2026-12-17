"""The Qwen chat and embedding models, served by Ollama."""

from dataclasses import dataclass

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


@dataclass(frozen=True)
class EmbeddingProfile:
    """What each embedding model expects, and how it scores."""

    dimensions: int
    query_prefix: str
    document_prefix: str
    min_similarity: float  # Measured on blog questions: unrelated chunks score below this.


EMBEDDING_PROFILES = {
    "qwen3-embedding": EmbeddingProfile(
        dimensions=1024,
        query_prefix="Instruct: Given a web search query, "
        "retrieve relevant passages that answer the query\nQuery:",
        document_prefix="",
        min_similarity=0.4,
    ),
    "meddiscover-nomic": EmbeddingProfile(
        dimensions=768,
        query_prefix="search_query: ",
        document_prefix="search_document: ",
        min_similarity=0.64,
    ),
}
embedding_profile = EMBEDDING_PROFILES[settings.embedding_model.split(":")[0]]

embeddings = OllamaEmbeddings(model=settings.embedding_model, base_url=settings.ollama_url)

"""Search the blog: the retrieval logic shared by every workflow."""

from typing import Literal

from langsmith import traceable
from pydantic import BaseModel, ConfigDict

from app.config import embedding_profile
from app.persistence import queries
from app.persistence.database import Session
from app.services.llm import embeddings


class SearchResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    url: str
    section: str
    content: str
    cosine_distance: float | None = None
    cosine_similarity: float | None = None
    text_rank: float | None = None


@traceable(run_type="retriever")
def search_blogs(
    query: str, strategy: Literal["semantic", "lexical"] = "semantic", limit: int = 5
) -> list[SearchResult]:
    """Return the blog chunks that best match the query, best first."""
    if strategy == "semantic":
        vector = embeddings.embed_query(embedding_profile.query_prefix + query)
        statement = queries.semantic_search(vector, embedding_profile.min_similarity, limit)
    else:
        statement = queries.lexical_search(query, limit)

    with Session() as session:
        return [SearchResult.model_validate(row) for row in session.execute(statement)]

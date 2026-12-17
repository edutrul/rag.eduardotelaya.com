"""Search the blog: the retrieval logic shared by every workflow."""

from typing import Literal

from langsmith import traceable
from pgvector import Vector
from psycopg.rows import class_row
from pydantic import BaseModel

from app.db import connect
from app.llm import embedding_profile, embeddings

# Cosine distance (<=>) goes from 0 (same direction) to 2 (opposite).
# There is no vector index, so PostgreSQL compares the query with every chunk.
SEMANTIC_SQL = """
SELECT id, title, url, section, content,
       embedding <=> %(vector)s AS cosine_distance,
       1 - (embedding <=> %(vector)s) AS cosine_similarity
FROM chunks
WHERE 1 - (embedding <=> %(vector)s) >= %(min_similarity)s
ORDER BY cosine_distance
LIMIT %(limit)s
"""

# Each chunk is compared using the stemming rules of its own language.
LEXICAL_SQL = """
SELECT id, title, url, section, content, ts_rank(search_text, query) AS text_rank
FROM chunks
JOIN (VALUES
    ('es', websearch_to_tsquery('spanish', %(query)s)),
    ('en', websearch_to_tsquery('english', %(query)s))
) AS queries (language, query) USING (language)
WHERE search_text @@ query
ORDER BY text_rank DESC
LIMIT %(limit)s
"""


class SearchResult(BaseModel):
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
        sql = SEMANTIC_SQL
        params = {
            "vector": Vector(embeddings.embed_query(embedding_profile.query_prefix + query)),
            "min_similarity": embedding_profile.min_similarity,
        }
    else:
        sql = LEXICAL_SQL
        params = {"query": query}

    with connect() as conn, conn.cursor(row_factory=class_row(SearchResult)) as cursor:
        return cursor.execute(sql, {**params, "limit": limit}).fetchall()

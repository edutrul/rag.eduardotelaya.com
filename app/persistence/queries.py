"""The database queries. Each function only builds its query, so it is easy to read and print."""

from sqlalchemy import Select, case, func, select
from sqlalchemy.dialects.postgresql import websearch_to_tsquery

from app.persistence.models import Chunk

RESULT_COLUMNS = (Chunk.id, Chunk.title, Chunk.url, Chunk.section, Chunk.content)


def semantic_search(vector: list[float], min_similarity: float, limit: int) -> Select:
    """Find the closest meanings.

    Cosine distance goes from 0 (same direction) to 2 (opposite). There is no vector index, so
    PostgreSQL compares the query with every chunk.
    """
    distance = Chunk.embedding.cosine_distance(vector)
    similarity = 1 - distance
    return (
        select(
            *RESULT_COLUMNS,
            distance.label("cosine_distance"),
            similarity.label("cosine_similarity"),
        )
        .where(similarity >= min_similarity)
        .order_by(distance)
        .limit(limit)
    )


def lexical_search(text: str, limit: int) -> Select:
    """Find the same words, using the word endings of each chunk's language."""
    words = case(
        (Chunk.language == "es", websearch_to_tsquery("spanish", text)),
        else_=websearch_to_tsquery("english", text),
    )
    rank = func.ts_rank(Chunk.search_text, words)
    return (
        select(*RESULT_COLUMNS, rank.label("text_rank"))
        .where(Chunk.search_text.bool_op("@@")(words))
        .order_by(rank.desc())
        .limit(limit)
    )


def post_versions() -> Select:
    """Return the hash of every stored post."""
    return select(Chunk.url, Chunk.post_hash).distinct()

"""Load blog posts into PostgreSQL: uv run python -m app.ingest path/to/_posts"""

import sys
from itertools import batched
from pathlib import Path

from pgvector import Vector

from app.blog import chunk_by_heading, parse_post
from app.db import SCHEMA, connect
from app.llm import embedding_profile, embeddings

EMBEDDING_BATCH_SIZE = 4  # Small batches let other requests to a shared Ollama in between.


def ingest(posts_dir: Path) -> int:
    """Replace every stored chunk with the current posts and return the chunk count."""
    posts = [parse_post(path) for path in sorted(posts_dir.glob("*.md"))]
    if not posts:
        raise ValueError(f"No Markdown posts found in {posts_dir}")
    rows = [(post, chunk) for post in posts for chunk in chunk_by_heading(post.body)]

    # The title and section give short chunks the context they need to be found.
    texts = [
        f"{embedding_profile.document_prefix}{post.title}\n{chunk.section}\n\n{chunk.content}"
        for post, chunk in rows
    ]
    vectors = [
        vector
        for batch in batched(texts, EMBEDDING_BATCH_SIZE)
        for vector in embeddings.embed_documents(list(batch))
    ]

    # One transaction: readers see either the old posts or the new ones.
    with connect() as conn:
        conn.execute(SCHEMA)
        with conn.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO chunks
                    (title, url, section, language, published_at, content, embedding)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    (
                        post.title,
                        post.url,
                        chunk.section,
                        post.language,
                        post.published_at,
                        chunk.content,
                        Vector(vector),
                    )
                    for (post, chunk), vector in zip(rows, vectors, strict=True)
                ],
            )
    print(f"Stored {len(rows)} chunks from {len(posts)} posts")
    return len(rows)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m app.ingest path/to/_posts")
    ingest(Path(sys.argv[1]))

"""Store the posts that changed, and remove the ones that no longer exist."""

import hashlib
from itertools import batched
from pathlib import Path

from sqlalchemy import delete

from app.config import embedding_profile, settings
from app.ingestion.blog import Post, chunk_by_heading, parse_post
from app.persistence.database import Session
from app.persistence.models import Chunk
from app.persistence.queries import post_versions
from app.services.llm import embeddings

EMBEDDING_BATCH_SIZE = 4  # Small batches let other requests to a shared Ollama in between.


def load_posts(posts_dir: Path) -> None:
    posts = [parse_post(path) for path in sorted(posts_dir.glob("*.md"))]
    if not posts:
        raise ValueError(f"No Markdown posts found in {posts_dir}")

    with Session() as session:
        stored = dict(session.execute(post_versions()).tuples().all())
    changed, outdated_urls = find_changes(posts, stored)
    chunks = [chunk for post in changed for chunk in build_chunks(post)]

    # One transaction: readers see either the old posts or the new ones.
    with Session.begin() as session:
        session.execute(delete(Chunk).where(Chunk.url.in_(outdated_urls)))
        session.add_all(chunks)
    removed = len(stored.keys() - {post.url for post in posts})
    print(f"{len(posts)} posts: {len(changed)} loaded ({len(chunks)} chunks), {removed} removed")


def find_changes(posts: list[Post], stored: dict[str, str]) -> tuple[list[Post], set[str]]:
    """Return the posts to load, and the stored URLs to delete first."""
    current = {post.url: hash_post(post) for post in posts}
    changed = [post for post in posts if stored.get(post.url) != current[post.url]]
    outdated = {url for url, post_hash in stored.items() if current.get(url) != post_hash}
    return changed, outdated


def hash_post(post: Post) -> str:
    """Identify what is stored: the post, how it is split and the model of its vectors."""
    version = f"{settings.embedding_model}\n{post}\n{chunk_by_heading(post.body)}"
    return hashlib.sha256(version.encode()).hexdigest()


def build_chunks(post: Post) -> list[Chunk]:
    sections = chunk_by_heading(post.body)
    # The title and section give short chunks the context they need to be found.
    texts = [
        f"{embedding_profile.document_prefix}{post.title}\n{part.section}\n\n{part.content}"
        for part in sections
    ]
    vectors = [
        vector
        for batch in batched(texts, EMBEDDING_BATCH_SIZE)
        for vector in embeddings.embed_documents(list(batch))
    ]
    return [
        Chunk(
            title=post.title,
            url=post.url,
            section=part.section,
            language=post.language,
            published_at=post.published_at,
            content=part.content,
            post_hash=hash_post(post),
            embedding=vector,
        )
        for part, vector in zip(sections, vectors, strict=True)
    ]

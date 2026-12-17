"""Database tables. After changing one, create a migration: see the README."""

from datetime import date
from typing import ClassVar

from pgvector.sqlalchemy import Vector
from sqlalchemy import BigInteger, Computed, Identity, Text
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.config import embedding_profile


class Base(DeclarativeBase):
    type_annotation_map: ClassVar = {str: Text}


class Chunk(Base):
    """A section of a blog post, with everything needed to find it and link to it."""

    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    title: Mapped[str]
    url: Mapped[str] = mapped_column(index=True)
    section: Mapped[str]
    language: Mapped[str]
    published_at: Mapped[date]
    content: Mapped[str]
    post_hash: Mapped[str]  # Changes when the post does, so only new versions are loaded.
    embedding: Mapped[list[float]] = mapped_column(Vector(embedding_profile.dimensions))
    # Each row is indexed in its own language, so word endings are handled for both.
    search_text: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed(
            """
            CASE language
                WHEN 'es' THEN to_tsvector('spanish', title || ' ' || section || ' ' || content)
                ELSE to_tsvector('english', title || ' ' || section || ' ' || content)
            END
            """,
            persisted=True,
        ),
    )

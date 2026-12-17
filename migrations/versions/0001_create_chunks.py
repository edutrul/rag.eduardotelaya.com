"""Create the chunks table."""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import TSVECTOR

from app.config import embedding_profile

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SEARCH_TEXT = """
CASE language
    WHEN 'es' THEN to_tsvector('spanish', title || ' ' || section || ' ' || content)
    ELSE to_tsvector('english', title || ' ' || section || ' ' || content)
END
"""


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "chunks",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("section", sa.Text, nullable=False),
        sa.Column("language", sa.Text, nullable=False),
        sa.Column("published_at", sa.Date, nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("post_hash", sa.Text, nullable=False),
        # The size depends on the embedding model, so each model needs its own database.
        sa.Column("embedding", Vector(embedding_profile.dimensions), nullable=False),
        sa.Column(
            "search_text", TSVECTOR, sa.Computed(SEARCH_TEXT, persisted=True), nullable=False
        ),
    )
    op.create_index("ix_chunks_url", "chunks", ["url"])


def downgrade() -> None:
    op.drop_table("chunks")

"""PostgreSQL connection and schema."""

import psycopg
from pgvector.psycopg import register_vector

from app.config import settings

# Each row is indexed for text search in its own language, so stemming works for both.
SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title        text NOT NULL,
    url          text NOT NULL,
    section      text NOT NULL,
    language     text NOT NULL,
    published_at date NOT NULL,
    content      text NOT NULL,
    embedding    vector(1024) NOT NULL,
    search_text  tsvector GENERATED ALWAYS AS (
        CASE language
            WHEN 'es' THEN to_tsvector('spanish', title || ' ' || section || ' ' || content)
            ELSE to_tsvector('english', title || ' ' || section || ' ' || content)
        END
    ) STORED
);
CREATE INDEX IF NOT EXISTS chunks_search_text ON chunks USING gin (search_text);
"""


def connect() -> psycopg.Connection:
    conn = psycopg.connect(settings.database_url, connect_timeout=5)
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)
    return conn

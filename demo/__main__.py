"""Show the vector search in DBeaver: uv run python -m demo "your question"

SQL can't turn text into a vector, so this saves the question's vector in demo.question first.
"""

import subprocess
import sys
from pathlib import Path

from sqlalchemy import text

from app.config import embedding_profile
from app.persistence.database import engine
from app.services.llm import embeddings

QUESTION = "¿Cómo configuro Apache Solr con DDEV?"
SQL_FILE = Path(__file__).with_name("classic_rag.sql")


def save_question(question: str) -> None:
    vector = embeddings.embed_query(embedding_profile.query_prefix + question)
    with engine.begin() as connection:
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS demo"))
        connection.execute(
            text("CREATE TABLE IF NOT EXISTS demo.question (question text, embedding vector)")
        )
        connection.execute(text("TRUNCATE demo.question"))
        connection.execute(
            text("INSERT INTO demo.question VALUES (:question, CAST(:vector AS vector))"),
            {"question": question, "vector": str(vector)},
        )


def open_dbeaver() -> None:
    connection = "name=RAG blog|create=false|connect=true"  # The README explains how to create it.
    subprocess.Popen(
        ["/Applications/DBeaver.app/Contents/MacOS/dbeaver", "-con", connection, "-f", SQL_FILE],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


question = " ".join(sys.argv[1:]) or QUESTION
save_question(question)
open_dbeaver()
print(f"Pregunta guardada: {question}")

"""Show the vector search in DBeaver: uv run python -m demo "your question"

SQL can't turn text into a vector, so this saves the question's vector in demo.question.
Then run classic_rag.sql in DBeaver.
"""

import subprocess
import sys

from sqlalchemy import text

from app.config import embedding_profile
from app.persistence.database import engine
from app.services.llm import embeddings

QUESTION = "¿Cómo configuro Apache Solr con DDEV?"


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


question = " ".join(sys.argv[1:]) or QUESTION
save_question(question)
subprocess.run(["open", "-a", "DBeaver"], check=True)
print(f"Pregunta guardada: {question}")

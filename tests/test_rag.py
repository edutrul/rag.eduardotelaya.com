"""These tests use the real database and models."""

import pytest
from fastapi.testclient import TestClient

from app.api.health import database_is_ready, models_are_ready
from app.main import app
from app.services.generation import NOT_COVERED

pytestmark = pytest.mark.skipif(
    not (database_is_ready() and models_are_ready()), reason="needs PostgreSQL and Ollama"
)
client = TestClient(app)


def test_answer_cites_the_original_post():
    response = client.post("/rag", json={"question": "¿Qué es el chunking en RAG?"}).json()
    assert any("chunking-for-rag" in reference["url"] for reference in response["references"])
    assert "[1]" in response["answer"]


def test_questions_outside_the_blog_are_not_answered():
    response = client.post("/rag", json={"question": "¿Cuál es la capital de Australia?"}).json()
    assert response["answer"] == NOT_COVERED
    assert response["references"] == []


def test_empty_questions_are_rejected():
    assert client.post("/rag", json={"question": ""}).status_code == 422

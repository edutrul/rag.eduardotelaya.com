"""These tests use the real database and embedding model."""

import pytest
from fastapi.testclient import TestClient

from app.api.health import database_is_ready, models_are_ready
from app.main import app
from app.services.retrieval import search_blogs

pytestmark = pytest.mark.skipif(
    not (database_is_ready() and models_are_ready()), reason="needs PostgreSQL and Ollama"
)


@pytest.mark.parametrize(
    ("query", "expected_url"),
    [
        ("¿Cómo configuro Apache Solr con DDEV?", "configure-apache-solr-with-ddev"),
        ("¿Qué es el chunking en RAG?", "chunking-for-rag-with-chonkie"),
        ("How do I expose localhost with Cloudflare?", "exponer-localhost-con-cloudflare"),
    ],
)
def test_semantic_search_finds_posts_in_either_language(query, expected_url):
    best = search_blogs(query)[0]
    assert expected_url in best.url
    assert best.cosine_similarity == pytest.approx(1 - best.cosine_distance)


def test_semantic_search_ignores_unrelated_questions():
    assert search_blogs("¿Cuál es la capital de Australia?") == []


@pytest.mark.parametrize("query", ["organizar tiempo", "organizando tiempos"])
def test_lexical_search_uses_spanish_stemming(query):
    assert "como-organizar-mi-tiempo" in search_blogs(query, "lexical")[0].url


def test_search_endpoint_returns_scores():
    results = TestClient(app).get("/search", params={"q": "xdebug"}).json()
    assert results[0]["cosine_similarity"] > 0.4

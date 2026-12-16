"""FastAPI entry point."""

from typing import Annotated, Literal

import httpx
import psycopg
from fastapi import FastAPI, Query, Response

from app.config import settings
from app.retrieval import SearchResult, search_blogs

app = FastAPI(title="RAG - eduardotelaya.com")


def database_is_ready() -> bool:
    try:
        with psycopg.connect(settings.database_url, connect_timeout=3) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


def models_are_ready() -> bool:
    """Check that Ollama is running and has both configured models."""
    try:
        response = httpx.get(f"{settings.ollama_url}/api/tags", timeout=3)
        response.raise_for_status()
    except httpx.HTTPError:
        return False
    installed = {model["name"] for model in response.json()["models"]}
    return {settings.llm_model, settings.embedding_model} <= installed


@app.get("/health")
def health(response: Response) -> dict[str, bool | str]:
    database, models = database_is_ready(), models_are_ready()
    if not (database and models):
        response.status_code = 503
    return {"database": database, "models": models, "llm_model": settings.llm_model}


@app.get("/search")
def search(
    q: Annotated[str, Query(min_length=2, max_length=500)],
    strategy: Literal["semantic", "lexical"] = "semantic",
) -> list[SearchResult]:
    """Show the raw search results, including cosine distance and similarity."""
    return search_blogs(q, strategy)

"""Check that the database and the models are available."""

import httpx
from fastapi import APIRouter, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.persistence.database import engine

router = APIRouter()


def database_is_ready() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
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


@router.get("/health")
def health(response: Response) -> dict[str, bool | str]:
    database, models = database_is_ready(), models_are_ready()
    if not (database and models):
        response.status_code = 503
    return {"database": database, "models": models, "llm_model": settings.llm_model}

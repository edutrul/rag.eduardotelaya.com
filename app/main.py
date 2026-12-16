"""FastAPI entry point."""

from pathlib import Path
from typing import Annotated, Literal

import httpx
import psycopg
from fastapi import FastAPI, Query, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.agentic_rag import agentic_rag_graph, list_chunks, list_searches
from app.citations import Reference, resolve_citations
from app.config import settings
from app.rag import rag_graph
from app.retrieval import SearchResult, search_blogs

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="RAG - eduardotelaya.com")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class Answer(BaseModel):
    answer: str
    references: list[Reference]
    searches: list[str]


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


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    return html.replace("__UI_LANGUAGE__", settings.ui_language)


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


@app.post("/rag")
def rag(body: Question) -> Answer:
    """Traditional RAG: one search, then one answer."""
    state = rag_graph.invoke({"question": body.question})
    answer, references = resolve_citations(state["answer"], state["chunks"])
    return Answer(answer=answer, references=references, searches=[body.question])


@app.post("/agentic-rag")
def agentic_rag(body: Question) -> Answer:
    """Agentic RAG: the model chooses its searches before answering."""
    state = agentic_rag_graph.invoke({"messages": [("human", body.question)]})
    answer, references = resolve_citations(state["messages"][-1].text, list_chunks(state))
    return Answer(answer=answer, references=references, searches=list_searches(state))

"""FastAPI entry point."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

import httpx
import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.adaptive_rag import adaptive_rag_graph
from app.agentic_rag import agentic_rag_graph, list_chunks, list_searches
from app.citations import Reference, list_posts, resolve_citations
from app.config import settings
from app.evaluated_rag import Evaluation, evaluated_rag_graph
from app.rag import NOT_COVERED, rag_graph
from app.rate_limit import RateLimit
from app.retrieval import SearchResult, search_blogs

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="RAG - eduardotelaya.com")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.blog_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class Answer(BaseModel):
    answer: str
    references: list[Reference]
    searches: list[str]
    strategy: str | None = None
    evaluation: Evaluation | None = None
    regenerations: int = 0


def build_answer(text: str, chunks: list[SearchResult], searches: list[str]) -> Answer:
    answer, references = resolve_citations(text, chunks)
    # Small models sometimes forget to cite, so fall back to the posts they were given.
    if not references and answer != NOT_COVERED:
        references = list_posts(chunks)
    return Answer(answer=answer, references=references, searches=searches)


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
    html = html.replace("__TRADITIONAL_ONLY__", str(settings.traditional_only).lower())
    return html.replace("__UI_LANGUAGE__", settings.ui_language)


@app.get("/health")
def health(response: Response) -> dict[str, bool | str]:
    database, models = database_is_ready(), models_are_ready()
    if not (database and models):
        response.status_code = 503
    return {"database": database, "models": models, "llm_model": settings.llm_model}


@app.get("/search", dependencies=[Depends(RateLimit(30))])
def search(
    q: Annotated[str, Query(min_length=2, max_length=500)],
    strategy: Literal["semantic", "lexical"] = "semantic",
) -> list[SearchResult]:
    """Show the raw search results, including cosine distance and similarity."""
    return search_blogs(q, strategy)


# Shared by every workflow, because answers are slow to generate.
answer_limit = RateLimit(settings.answers_per_minute)


def needs_larger_model() -> None:
    """Turn off the modes that a small model cannot handle."""
    if settings.traditional_only:
        raise HTTPException(404, "This mode is not available in the online demo.")


# The model is deterministic, so a repeated question can reuse its answer.
@lru_cache(maxsize=settings.cached_answers)
def answer_once(question: str) -> Answer:
    state = rag_graph.invoke({"question": question})
    return build_answer(state["answer"], state["chunks"], [question])


@app.post("/rag", dependencies=[Depends(answer_limit)])
def rag(body: Question) -> Answer:
    """Traditional RAG: one search, then one answer."""
    return answer_once(body.question)


@app.post("/agentic-rag", dependencies=[Depends(needs_larger_model), Depends(answer_limit)])
def agentic_rag(body: Question) -> Answer:
    """Agentic RAG: the model chooses its searches before answering."""
    state = agentic_rag_graph.invoke({"messages": [("human", body.question)]})
    return build_answer(state["messages"][-1].text, list_chunks(state), list_searches(state))


@app.post("/evaluated-rag", dependencies=[Depends(needs_larger_model), Depends(answer_limit)])
def evaluated_rag(body: Question) -> Answer:
    """Traditional RAG, with a judge that can reject the answer or ask for a new one."""
    state = evaluated_rag_graph.invoke({"question": body.question})
    answer = build_answer(state["answer"], state["chunks"], [body.question])
    answer.evaluation = state["evaluation"]
    answer.regenerations = state.get("regenerations", 0)
    return answer


@app.post("/adaptive-rag", dependencies=[Depends(needs_larger_model), Depends(answer_limit)])
def adaptive_rag(body: Question) -> Answer:
    """Adaptive RAG: a router picks Traditional or Agentic RAG for each question."""
    state = adaptive_rag_graph.invoke({"question": body.question})
    answer = build_answer(state["answer"], state["chunks"], state["searches"])
    answer.strategy = state["route"].strategy
    return answer

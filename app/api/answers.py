"""One endpoint for each workflow."""

from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException

from app.api.rate_limit import RateLimit
from app.api.schemas import Answer, Question
from app.config import settings
from app.services.citations import list_posts, resolve_citations
from app.services.generation import NOT_COVERED
from app.services.retrieval import SearchResult
from app.workflow.graphs.adaptive import adaptive_rag_graph
from app.workflow.graphs.agentic import agentic_rag_graph
from app.workflow.graphs.evaluated import evaluated_rag_graph
from app.workflow.graphs.traditional import rag_graph
from app.workflow.state import list_chunks, list_searches


def needs_larger_model() -> None:
    """Turn off the modes that a small model cannot handle."""
    if settings.traditional_only:
        raise HTTPException(404, "This mode is not available in the online demo.")


# Shared by every workflow, because answers are slow to generate.
answer_limit = Depends(RateLimit(settings.answers_per_minute))
larger_model = Depends(needs_larger_model)

router = APIRouter()


def build_answer(text: str, chunks: list[SearchResult], searches: list[str]) -> Answer:
    answer, references = resolve_citations(text, chunks)
    # Small models sometimes forget to cite, so fall back to the posts they were given.
    if not references and answer != NOT_COVERED:
        references = list_posts(chunks)
    return Answer(answer=answer, references=references, searches=searches)


# The model is deterministic, so a repeated question can reuse its answer.
@lru_cache(maxsize=settings.cached_answers)
def answer_once(question: str) -> Answer:
    state = rag_graph.invoke({"question": question})
    return build_answer(state["answer"], state["chunks"], [question])


@router.post("/rag", dependencies=[answer_limit])
def rag(body: Question) -> Answer:
    """Traditional RAG: one search, then one answer."""
    return answer_once(body.question)


@router.post("/agentic-rag", dependencies=[larger_model, answer_limit])
def agentic_rag(body: Question) -> Answer:
    """Agentic RAG: the model chooses its searches before answering."""
    state = agentic_rag_graph.invoke({"messages": [("human", body.question)]})
    return build_answer(state["messages"][-1].text, list_chunks(state), list_searches(state))


@router.post("/evaluated-rag", dependencies=[larger_model, answer_limit])
def evaluated_rag(body: Question) -> Answer:
    """Traditional RAG, with a judge that can reject the answer or ask for a new one."""
    state = evaluated_rag_graph.invoke({"question": body.question})
    answer = build_answer(state["answer"], state["chunks"], [body.question])
    answer.evaluation = state["evaluation"]
    answer.regenerations = state.get("regenerations", 0)
    return answer


@router.post("/adaptive-rag", dependencies=[larger_model, answer_limit])
def adaptive_rag(body: Question) -> Answer:
    """Adaptive RAG: a router picks Traditional or Agentic RAG for each question."""
    state = adaptive_rag_graph.invoke({"question": body.question})
    answer = build_answer(state["answer"], state["chunks"], state["searches"])
    answer.strategy = state["route"].strategy
    return answer

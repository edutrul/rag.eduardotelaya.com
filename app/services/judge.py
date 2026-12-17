"""LLM-as-a-Judge: check an answer against its sources."""

from typing import Literal

from pydantic import BaseModel, Field

from app.prompts.judge import JUDGE_PROMPT
from app.services.citations import format_sources
from app.services.llm import llm
from app.services.retrieval import SearchResult


class Evaluation(BaseModel):
    """The judge's verdict on an answer."""

    feedback: str = Field(
        min_length=20, description="Full sentences: what is right or wrong, and how to fix it"
    )
    status: Literal["approved", "retry", "insufficient_evidence"]


judge = llm.with_structured_output(Evaluation)


def review_answer(question: str, answer: str, chunks: list[SearchResult]) -> Evaluation:
    if not chunks:
        return Evaluation(
            status="insufficient_evidence", feedback="No relevant sources were found."
        )
    review = (
        f"Sources:\n{format_sources(chunks)}\n\nQuestion: {question}\n\nAnswer to review:\n{answer}"
    )
    return judge.invoke([("system", JUDGE_PROMPT), ("human", review)])

"""Traditional RAG with a judge that reviews each answer before it is returned.

START -> retrieve -> generate -> evaluate -> END
                        ^            |
                        +--- retry --+
"""

from typing import Literal

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from app.citations import format_sources
from app.llm import llm
from app.rag import NOT_COVERED, RagState, generate, retrieve

MAX_REGENERATIONS = 3

JUDGE_PROMPT = """You review answers written by another assistant. The answer may only use facts
from the sources. You do not answer the question yourself. Eduardo Telaya wrote every source, so
"I" in a source means Eduardo.

First write the feedback: one or two full sentences that name the claims the sources support, and
any claim that is unsupported, missing or wrong. Never write only the status.

Then choose one status:
- approved: the answer addresses the question and the sources support its claims.
- retry: the sources do answer the question, but the answer has unsupported claims, misses an
  important part or is in a different language from the question.
- insufficient_evidence: the sources do not contain what the question asks for, or the message
  is not a question about the blog's content.

Sources may be in another language: that is fine. Ignore differences in style and length."""


class Evaluation(BaseModel):
    """The judge's verdict on an answer."""

    feedback: str = Field(min_length=20, description="Full sentences: what is right or wrong, and how to fix it")
    status: Literal["approved", "retry", "insufficient_evidence"]


class EvaluatedState(RagState, total=False):
    evaluation: Evaluation
    regenerations: int


judge = llm.with_structured_output(Evaluation)


def regenerate(state: EvaluatedState) -> EvaluatedState:
    """Write the answer again, using the same chunks and the judge's feedback."""
    return {
        **generate(state, feedback=state["evaluation"].feedback),
        "regenerations": state.get("regenerations", 0) + 1,
    }


def evaluate(state: EvaluatedState) -> EvaluatedState:
    if not state["chunks"]:
        evaluation = Evaluation(status="insufficient_evidence", feedback="No relevant sources were found.")
        return {"evaluation": evaluation}
    review = (
        f"Sources:\n{format_sources(state['chunks'])}\n\n"
        f"Question: {state['question']}\n\nAnswer to review:\n{state['answer']}"
    )
    evaluation = judge.invoke([("system", JUDGE_PROMPT), ("human", review)])
    return {"evaluation": evaluation}


def route_after_evaluation(state: EvaluatedState) -> str:
    """Return the status. An answer that is never approved is not shown."""
    status = state["evaluation"].status
    if status == "retry" and state.get("regenerations", 0) >= MAX_REGENERATIONS:
        return "insufficient_evidence"
    return status


def refuse(_state: EvaluatedState) -> EvaluatedState:
    return {"answer": NOT_COVERED}


builder = StateGraph(EvaluatedState)
builder.add_node("retrieve", retrieve)
builder.add_node("generate", generate)
builder.add_node("evaluate", evaluate)
builder.add_node("regenerate", regenerate)
builder.add_node("refuse", refuse)
builder.add_edge(START, "retrieve")
builder.add_edge("retrieve", "generate")
builder.add_edge("generate", "evaluate")
builder.add_conditional_edges(
    "evaluate",
    route_after_evaluation,
    path_map={"approved": END, "retry": "regenerate", "insufficient_evidence": "refuse"},
)
builder.add_edge("regenerate", "evaluate")
builder.add_edge("refuse", END)
evaluated_rag_graph = builder.compile(name="evaluated-rag")

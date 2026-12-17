"""Review the answer, and decide what happens with it."""

from app.services.generation import NOT_COVERED
from app.services.judge import review_answer
from app.workflow.state import EvaluatedState

MAX_REGENERATIONS = 3


def evaluate(state: EvaluatedState) -> EvaluatedState:
    return {"evaluation": review_answer(state["question"], state["answer"], state["chunks"])}


def route_after_evaluation(state: EvaluatedState) -> str:
    """Return the status. An answer that is never approved is not shown."""
    status = state["evaluation"].status
    if status == "retry" and state.get("regenerations", 0) >= MAX_REGENERATIONS:
        return "insufficient_evidence"
    return status


def refuse(_state: EvaluatedState) -> EvaluatedState:
    return {"answer": NOT_COVERED}

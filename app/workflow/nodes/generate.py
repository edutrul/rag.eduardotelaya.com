"""Write the answer, or write it again after a review."""

from app.services.generation import write_answer
from app.workflow.state import EvaluatedState, RagState


def generate(state: RagState) -> RagState:
    return {"answer": write_answer(state["question"], state["chunks"])}


def regenerate(state: EvaluatedState) -> EvaluatedState:
    """Use the same chunks, the rejected answer and the judge's feedback."""
    answer = write_answer(
        state["question"],
        state["chunks"],
        rejected_answer=state["answer"],
        feedback=state["evaluation"].feedback,
    )
    return {"answer": answer, "regenerations": state.get("regenerations", 0) + 1}

"""Score an answer. Each function becomes a column in LangSmith."""

from app.services.generation import NOT_COVERED
from app.services.judge import review_answer


def expected_posts_cited(outputs: dict, reference_outputs: dict) -> float:
    """Share of the expected posts that were cited. Off-topic questions must cite nothing."""
    expected, cited = reference_outputs["posts"], outputs["cited"]
    if not expected:
        return float(not cited)
    return sum(any(slug in url for url in cited) for slug in expected) / len(expected)


def faithful(inputs: dict, outputs: dict) -> bool:
    """Whether the judge finds the answer complete and supported by its sources."""
    if outputs["answer"] == NOT_COVERED:
        return True  # It makes no claims. expected_posts_cited catches a wrong refusal.
    verdict = review_answer(inputs["question"], outputs["answer"], outputs["chunks"])
    return verdict.status == "approved"


def correct_strategy(outputs: dict, reference_outputs: dict) -> bool:
    return outputs["strategy"] == reference_outputs["strategy"]

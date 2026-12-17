"""Write answers from the sources."""

from app.config import settings
from app.prompts.answer import ANSWER_PROMPT
from app.services.citations import format_sources
from app.services.llm import llm
from app.services.retrieval import SearchResult

NOT_COVERED = {
    "es": "No encontré información sobre eso en el blog.",
    "en": "I could not find anything about that in the blog.",
}[settings.ui_language]


def write_answer(
    question: str, chunks: list[SearchResult], rejected_answer: str = "", feedback: str = ""
) -> str:
    # Without sources the model would answer from memory, so do not ask it.
    if not chunks:
        return NOT_COVERED
    request = f"Sources:\n{format_sources(chunks)}\n\nQuestion: {question}"
    if feedback:
        request += (
            f"\n\nYour previous answer was rejected:\n{rejected_answer}\n\n"
            f"Reviewer feedback: {feedback}\n\nWrite a corrected answer to the question."
        )
    return llm.invoke([("system", ANSWER_PROMPT), ("human", request)]).text

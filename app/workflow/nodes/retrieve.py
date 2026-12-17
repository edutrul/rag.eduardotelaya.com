"""Search the blog once, using the question itself."""

from app.config import settings
from app.services.retrieval import search_blogs
from app.workflow.state import RagState


def retrieve(state: RagState) -> RagState:
    return {"chunks": search_blogs(state["question"], limit=settings.sources_per_answer)}

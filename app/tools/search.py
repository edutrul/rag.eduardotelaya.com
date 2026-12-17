"""The search tool that the agent can call."""

from langchain_core.tools import tool

from app.services.citations import format_sources
from app.services.retrieval import SearchResult, search_blogs

CHUNKS_PER_SEARCH = 4


@tool(response_format="content_and_artifact")
def search(query: str) -> tuple[str, list[SearchResult]]:
    """Search Eduardo Telaya's blog posts. Use one short query about a single topic."""
    chunks = search_blogs(query, limit=CHUNKS_PER_SEARCH)
    # The model reads the text. The artifact keeps the original chunks for the references.
    return format_sources(chunks) or "No results.", chunks

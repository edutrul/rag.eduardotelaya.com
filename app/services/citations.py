"""Show sources to the model, and turn its citations into links to the posts."""

import re
from collections.abc import Iterable

from pydantic import BaseModel

from app.services.retrieval import SearchResult

CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


class Reference(BaseModel):
    number: int
    title: str
    url: str


def format_sources(chunks: Iterable[SearchResult]) -> str:
    """Label each chunk with its id, which is what the model cites."""
    return "\n\n".join(
        f'<source id="{chunk.id}" title="{chunk.title}" section="{chunk.section}">\n'
        f"{chunk.content}\n</source>"
        for chunk in chunks
    )


def resolve_citations(answer: str, chunks: Iterable[SearchResult]) -> tuple[str, list[Reference]]:
    """Replace cited chunk ids with post numbers, and list the posts that were cited."""
    chunks_by_id = {chunk.id: chunk for chunk in chunks}
    references: dict[str, Reference] = {}

    def replace(match: re.Match[str]) -> str:
        ids = [int(value) for value in match[1].split(",")]
        cited = [chunks_by_id[id_] for id_ in ids if id_ in chunks_by_id]
        if not cited:
            return match[0]  # Not a citation: for example, items[0] in a code sample.
        for chunk in cited:
            references.setdefault(
                chunk.url,
                Reference(number=len(references) + 1, title=chunk.title, url=chunk.url),
            )
        numbers = sorted({references[chunk.url].number for chunk in cited})
        return "".join(f"[{number}]" for number in numbers)

    return CITATION.sub(replace, answer), list(references.values())


def list_posts(chunks: Iterable[SearchResult]) -> list[Reference]:
    """List each post once, in the order it was found."""
    titles = {chunk.url: chunk.title for chunk in chunks}
    return [
        Reference(number=number, title=title, url=url)
        for number, (url, title) in enumerate(titles.items(), start=1)
    ]

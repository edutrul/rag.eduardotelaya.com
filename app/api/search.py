"""Show the raw search results, including cosine distance and similarity."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.api.rate_limit import RateLimit
from app.services.retrieval import SearchResult, search_blogs

router = APIRouter()


@router.get("/search", dependencies=[Depends(RateLimit(30))])
def search(
    q: Annotated[str, Query(min_length=2, max_length=500)],
    strategy: Literal["semantic", "lexical"] = "semantic",
) -> list[SearchResult]:
    return search_blogs(q, strategy)

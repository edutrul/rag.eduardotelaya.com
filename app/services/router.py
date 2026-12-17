"""Decide which strategy suits a question."""

from typing import Literal

from pydantic import BaseModel

from app.prompts.router import ROUTER_PROMPT
from app.services.llm import llm


class Route(BaseModel):
    """The search strategy for a question."""

    strategy: Literal["traditional", "agentic"]


router = llm.with_structured_output(Route)


def pick_strategy(question: str) -> Route:
    return router.invoke([("system", ROUTER_PROMPT), ("human", question)])

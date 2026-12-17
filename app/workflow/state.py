"""The data each workflow passes between its nodes."""

from typing import TypedDict

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.graph import MessagesState

from app.services.judge import Evaluation
from app.services.retrieval import SearchResult
from app.services.router import Route


class Question(TypedDict):
    """What a workflow needs to start."""

    question: str


class RagState(TypedDict, total=False):
    question: str
    chunks: list[SearchResult]
    answer: str


class EvaluatedState(RagState, total=False):
    evaluation: Evaluation
    regenerations: int


class AdaptiveState(RagState, total=False):
    route: Route
    searches: list[str]


# The agentic workflow uses LangGraph's MessagesState: its whole history is a list of messages.


def list_searches(state: MessagesState) -> list[str]:
    return [
        call["args"].get("query", "")
        for message in state["messages"]
        if isinstance(message, AIMessage)
        for call in message.tool_calls
    ]


def list_chunks(state: MessagesState) -> list[SearchResult]:
    return [
        chunk
        for message in state["messages"]
        if isinstance(message, ToolMessage)
        for chunk in message.artifact or []
    ]

"""Adaptive RAG: a router picks Traditional or Agentic RAG for each question.

START -> choose_strategy -> traditional -> END
                         -> agentic     -> END
"""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from app.agentic_rag import agentic_rag_graph, list_chunks, list_searches
from app.llm import llm
from app.rag import rag_graph
from app.retrieval import SearchResult

ROUTER_PROMPT = """Choose how to search a blog for the user's question. Do not answer it.

Ask yourself: would one blog post normally answer the whole question?

- traditional: yes, one post is enough. Asking what something is, why it matters and how it
  works is still one subject.
- agentic: no, the question joins separate subjects that belong in different posts, or
  compares two things.

Examples:
- "What is Docker, why is it useful and how does it work?" -> traditional
- "What can chess teach me about management?" -> traditional
- "How do I install ESLint and Prettier in Vite?" -> traditional
- "How do I install Git, and how do I prepare for an interview?" -> agentic
- "Compare Git with Docker" -> agentic"""


class Route(BaseModel):
    """The search strategy for a question."""

    strategy: Literal["traditional", "agentic"]


class AdaptiveState(TypedDict, total=False):
    question: str
    route: Route
    answer: str
    chunks: list[SearchResult]
    searches: list[str]


router = llm.with_structured_output(Route)


def choose_strategy(state: AdaptiveState) -> AdaptiveState:
    """Its own node, so each decision can be inspected and evaluated in LangSmith."""
    return {"route": router.invoke([("system", ROUTER_PROMPT), ("human", state["question"])])}


def traditional(state: AdaptiveState) -> AdaptiveState:
    result = rag_graph.invoke({"question": state["question"]})
    return {
        "answer": result["answer"],
        "chunks": result["chunks"],
        "searches": [state["question"]],
    }


def agentic(state: AdaptiveState) -> AdaptiveState:
    result = agentic_rag_graph.invoke({"messages": [("human", state["question"])]})
    return {
        "answer": result["messages"][-1].text,
        "chunks": list_chunks(result),
        "searches": list_searches(result),
    }


builder = StateGraph(AdaptiveState)
builder.add_node("choose_strategy", choose_strategy)
builder.add_node("traditional", traditional)
builder.add_node("agentic", agentic)
builder.add_edge(START, "choose_strategy")
builder.add_conditional_edges(
    "choose_strategy",
    lambda state: state["route"].strategy,
    path_map={"traditional": "traditional", "agentic": "agentic"},
)
builder.add_edge("traditional", END)
builder.add_edge("agentic", END)
adaptive_rag_graph = builder.compile(name="adaptive-rag")

"""Choose a strategy, then run the workflow that implements it."""

from app.services.router import pick_strategy
from app.workflow.graphs.agentic import agentic_rag_graph
from app.workflow.graphs.traditional import rag_graph
from app.workflow.state import AdaptiveState, list_chunks, list_searches


def choose_strategy(state: AdaptiveState) -> AdaptiveState:
    """Its own node, so each decision can be inspected and evaluated in LangSmith."""
    return {"route": pick_strategy(state["question"])}


def route_after_choice(state: AdaptiveState) -> str:
    return state["route"].strategy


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

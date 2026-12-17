"""Adaptive RAG: a router picks Traditional or Agentic RAG for each question.

START -> choose_strategy -> traditional -> END
                         -> agentic     -> END
"""

from langgraph.graph import END, START, StateGraph

from app.workflow.nodes.strategy import agentic, choose_strategy, route_after_choice, traditional
from app.workflow.state import AdaptiveState, Question

builder = StateGraph(AdaptiveState, input_schema=Question)
builder.add_node("choose_strategy", choose_strategy)
builder.add_node("traditional", traditional)
builder.add_node("agentic", agentic)
builder.add_edge(START, "choose_strategy")
builder.add_conditional_edges(
    "choose_strategy",
    route_after_choice,
    path_map={"traditional": "traditional", "agentic": "agentic"},
)
builder.add_edge("traditional", END)
builder.add_edge("agentic", END)
adaptive_rag_graph = builder.compile(name="adaptive-rag")

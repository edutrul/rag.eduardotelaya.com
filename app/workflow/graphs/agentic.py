"""Agentic RAG: the model decides what to search, and whether to search again.

START -> agent -> tools -> agent -> ... -> END
"""

from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from app.tools.search import search
from app.workflow.nodes.agent import agent, route_after_agent

builder = StateGraph(MessagesState)
builder.add_node("agent", agent)
builder.add_node("tools", ToolNode([search]))
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", route_after_agent)
builder.add_edge("tools", "agent")
agentic_rag_graph = builder.compile(name="agentic-rag")

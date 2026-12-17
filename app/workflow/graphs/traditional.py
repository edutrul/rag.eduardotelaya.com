"""Traditional RAG: always search once, then answer. START -> retrieve -> generate -> END"""

from langgraph.graph import END, START, StateGraph

from app.workflow.nodes.generate import generate
from app.workflow.nodes.retrieve import retrieve
from app.workflow.state import Question, RagState

builder = StateGraph(RagState, input_schema=Question)
builder.add_node("retrieve", retrieve)
builder.add_node("generate", generate)
builder.add_edge(START, "retrieve")
builder.add_edge("retrieve", "generate")
builder.add_edge("generate", END)
rag_graph = builder.compile(name="traditional-rag")

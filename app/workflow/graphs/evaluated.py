"""Traditional RAG with a judge that reviews each answer before it is returned.

START -> retrieve -> generate -> evaluate -> END
                        ^            |
                        +--- retry --+
"""

from langgraph.graph import END, START, StateGraph

from app.workflow.nodes.evaluate import evaluate, refuse, route_after_evaluation
from app.workflow.nodes.generate import generate, regenerate
from app.workflow.nodes.retrieve import retrieve
from app.workflow.state import EvaluatedState, Question

builder = StateGraph(EvaluatedState, input_schema=Question)
builder.add_node("retrieve", retrieve)
builder.add_node("generate", generate)
builder.add_node("evaluate", evaluate)
builder.add_node("regenerate", regenerate)
builder.add_node("refuse", refuse)
builder.add_edge(START, "retrieve")
builder.add_edge("retrieve", "generate")
builder.add_edge("generate", "evaluate")
builder.add_conditional_edges(
    "evaluate",
    route_after_evaluation,
    path_map={"approved": END, "retry": "regenerate", "insufficient_evidence": "refuse"},
)
builder.add_edge("regenerate", "evaluate")
builder.add_edge("refuse", END)
evaluated_rag_graph = builder.compile(name="evaluated-rag")

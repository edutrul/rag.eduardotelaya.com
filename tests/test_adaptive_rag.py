import pytest
from langchain_core.messages import AIMessage

from app.api.health import models_are_ready
from app.services import router
from app.services.router import Route, pick_strategy
from app.workflow.graphs.adaptive import adaptive_rag_graph
from app.workflow.nodes import strategy as strategy_nodes


class FakeGraph:
    def __init__(self, result: dict):
        self.result, self.calls = result, 0

    def invoke(self, _input):
        self.calls += 1
        return self.result


@pytest.mark.parametrize("strategy", ["traditional", "agentic"])
def test_only_the_chosen_strategy_runs(monkeypatch, strategy):
    graphs = {
        "traditional": FakeGraph({"answer": "From traditional", "chunks": []}),
        "agentic": FakeGraph({"messages": [AIMessage("From agentic")]}),
    }
    monkeypatch.setattr(strategy_nodes, "rag_graph", graphs["traditional"])
    monkeypatch.setattr(strategy_nodes, "agentic_rag_graph", graphs["agentic"])
    monkeypatch.setattr(router, "router", FakeGraph(Route(strategy=strategy)))

    state = adaptive_rag_graph.invoke({"question": "Question?"})

    assert state["answer"] == f"From {strategy}"
    assert {name: graph.calls for name, graph in graphs.items()} == {
        "traditional": int(strategy == "traditional"),
        "agentic": int(strategy == "agentic"),
    }


@pytest.mark.skipif(not models_are_ready(), reason="needs Ollama")
@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("¿Cómo configuro Apache Solr con DDEV?", "traditional"),
        ("¿Cómo configuro PHPUnit en Drupal y cómo activo Xdebug en PhpStorm?", "agentic"),
    ],
)
def test_the_router_picks_a_suitable_strategy(question, expected):
    assert pick_strategy(question).strategy == expected

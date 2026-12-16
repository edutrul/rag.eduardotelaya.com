import pytest
from langchain_core.messages import AIMessage

from app import adaptive_rag
from app.adaptive_rag import Route, adaptive_rag_graph, choose_strategy
from app.main import models_are_ready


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
    monkeypatch.setattr(adaptive_rag, "rag_graph", graphs["traditional"])
    monkeypatch.setattr(adaptive_rag, "agentic_rag_graph", graphs["agentic"])
    monkeypatch.setattr(adaptive_rag, "router", FakeGraph(Route(strategy=strategy)))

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
    assert choose_strategy({"question": question})["route"].strategy == expected

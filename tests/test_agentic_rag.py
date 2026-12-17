import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.api.health import database_is_ready, models_are_ready
from app.main import app
from app.services.generation import NOT_COVERED
from app.services.retrieval import SearchResult
from app.tools import search as search_tool
from app.workflow.graphs.agentic import agentic_rag_graph
from app.workflow.nodes import agent
from app.workflow.state import list_searches

CHUNK = SearchResult(id=1, title="Post", url="/post", section="", content="Texto")


class FakeModel:
    """Replies with the same message every time, and counts its calls."""

    def __init__(self, text: str = "", search: bool = False):
        self.text, self.search, self.calls = text, search, 0

    def invoke(self, _messages):
        self.calls += 1
        call = {"name": "search", "args": {"query": "tema"}, "id": f"call-{self.calls}"}
        return AIMessage(self.text, tool_calls=[call] if self.search else [])


def run(monkeypatch, with_tools: FakeModel, without_tools: FakeModel, chunks: list):
    monkeypatch.setattr(agent, "llm_with_tools", with_tools)
    monkeypatch.setattr(agent, "llm", without_tools)
    monkeypatch.setattr(search_tool, "search_blogs", lambda query, limit: chunks)
    return agentic_rag_graph.invoke({"messages": [("human", "¿Pregunta?")]})


def test_the_agent_must_answer_after_the_last_round(monkeypatch):
    always_searches = FakeModel(search=True)
    state = run(monkeypatch, always_searches, FakeModel("Respuesta [1]"), [CHUNK])
    assert always_searches.calls == agent.MAX_SEARCH_ROUNDS
    assert state["messages"][-1].text == "Respuesta [1]"


def test_a_skipped_search_falls_back_to_the_question(monkeypatch):
    state = run(monkeypatch, FakeModel("Respuesta"), FakeModel(), [CHUNK])
    assert list_searches(state) == ["¿Pregunta?"]
    assert state["messages"][-1].text == "Respuesta"


def test_no_results_means_no_answer(monkeypatch):
    state = run(monkeypatch, FakeModel("De memoria"), FakeModel(), [])
    assert state["messages"][-1].text == NOT_COVERED


@pytest.mark.skipif(
    not (database_is_ready() and models_are_ready()), reason="needs PostgreSQL and Ollama"
)
def test_two_topics_become_two_searches():
    question = "¿Cómo configuro PHPUnit en Drupal y cómo activo Xdebug en PhpStorm?"
    response = TestClient(app).post("/agentic-rag", json={"question": question}).json()
    urls = " ".join(reference["url"] for reference in response["references"])
    assert len(response["searches"]) >= 2
    assert "phpunit" in urls and "xdebug" in urls

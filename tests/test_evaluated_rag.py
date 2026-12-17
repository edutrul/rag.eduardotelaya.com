import pytest

from app.services import generation, judge
from app.services.generation import NOT_COVERED
from app.services.judge import Evaluation
from app.services.retrieval import SearchResult
from app.workflow.graphs.evaluated import evaluated_rag_graph
from app.workflow.nodes import retrieve
from app.workflow.nodes.evaluate import MAX_REGENERATIONS

CHUNK = SearchResult(id=1, title="Post", url="/post", section="", content="Texto")
FEEDBACK = "The answer needs a source for its claim."


class FakeJudge:
    def __init__(self, *statuses: str):
        self.statuses = iter(statuses)

    def invoke(self, _messages):
        return Evaluation(status=next(self.statuses), feedback=FEEDBACK)


class FakeWriter:
    def __init__(self):
        self.requests: list[str] = []

    def invoke(self, messages):
        self.requests.append(messages[-1][1])
        return type("Response", (), {"text": f"Answer {len(self.requests)}"})


@pytest.fixture
def run(monkeypatch):
    def _run(*statuses: str, chunks=(CHUNK,)):
        writer = FakeWriter()
        monkeypatch.setattr(retrieve, "search_blogs", lambda question, limit: list(chunks))
        monkeypatch.setattr(generation, "llm", writer)
        monkeypatch.setattr(judge, "judge", FakeJudge(*statuses))
        return evaluated_rag_graph.invoke({"question": "Question?"}), writer

    return _run


def test_approved_answers_are_returned(run):
    state, writer = run("approved")
    assert state["answer"] == "Answer 1"
    assert len(writer.requests) == 1


def test_retry_rewrites_the_answer_with_the_feedback(run):
    state, writer = run("retry", "approved")
    assert state["answer"] == "Answer 2"
    assert state["regenerations"] == 1
    assert FEEDBACK in writer.requests[1]


def test_answers_that_are_never_approved_are_not_shown(run):
    state, writer = run(*["retry"] * (MAX_REGENERATIONS + 1))
    assert state["answer"] == NOT_COVERED
    assert len(writer.requests) == 1 + MAX_REGENERATIONS


def test_insufficient_evidence_is_refused(run):
    assert run("insufficient_evidence")[0]["answer"] == NOT_COVERED


def test_the_judge_is_not_called_without_sources(run):
    state, writer = run(chunks=())
    assert state["evaluation"].status == "insufficient_evidence"
    assert writer.requests == []

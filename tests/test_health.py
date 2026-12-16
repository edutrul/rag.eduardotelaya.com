from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_health_is_ok_when_everything_is_ready(monkeypatch):
    monkeypatch.setattr(main, "database_is_ready", lambda: True)
    monkeypatch.setattr(main, "models_are_ready", lambda: True)
    assert client.get("/health").status_code == 200


def test_health_fails_when_the_database_is_down(monkeypatch):
    monkeypatch.setattr(main, "database_is_ready", lambda: False)
    monkeypatch.setattr(main, "models_are_ready", lambda: True)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["database"] is False

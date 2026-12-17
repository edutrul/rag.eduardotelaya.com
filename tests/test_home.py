from dataclasses import replace

from fastapi.testclient import TestClient

from app import main
from app.config import settings

client = TestClient(main.app)


def test_home_uses_the_configured_language():
    assert f'<html lang="{settings.ui_language}"' in client.get("/").text


def test_home_assets_are_served():
    for path in ("app.js", "style.css", "vendor/marked.umd.js", "vendor/purify.min.js"):
        assert client.get(f"/static/{path}").status_code == 200


def test_online_demo_only_offers_traditional_rag(monkeypatch):
    monkeypatch.setattr(main, "settings", replace(settings, traditional_only=True))
    assert 'data-traditional-only="true"' in client.get("/").text
    for mode in ("agentic-rag", "evaluated-rag", "adaptive-rag"):
        assert client.post(f"/{mode}", json={"question": "Hola"}).status_code == 404

from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)


def test_home_uses_the_configured_language():
    assert f'<html lang="{settings.ui_language}">' in client.get("/").text


def test_home_assets_are_served():
    for path in ("app.js", "style.css", "vendor/marked.umd.js", "vendor/purify.min.js"):
        assert client.get(f"/static/{path}").status_code == 200

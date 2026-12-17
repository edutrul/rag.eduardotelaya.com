from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.api.rate_limit import RateLimit
from app.main import app


def test_requests_over_the_limit_are_rejected():
    limited = FastAPI()
    limited.get("/", dependencies=[Depends(RateLimit(2))])(lambda: "ok")
    client = TestClient(limited)
    assert [client.get("/").status_code for _ in range(3)] == [200, 200, 429]


def test_only_the_blog_may_call_the_api_from_a_browser():
    client = TestClient(app)
    blog = client.get("/", headers={"Origin": "https://eduardotelaya.com"})
    other = client.get("/", headers={"Origin": "https://example.com"})
    assert blog.headers["access-control-allow-origin"] == "https://eduardotelaya.com"
    assert "access-control-allow-origin" not in other.headers

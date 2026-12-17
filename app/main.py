"""FastAPI entry point: the demo page and the API."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.api import answers, health, search
from app.config import settings

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="RAG - eduardotelaya.com")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.blog_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(answers.router)
app.include_router(search.router)
app.include_router(health.router)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    html = html.replace("__TRADITIONAL_ONLY__", str(settings.traditional_only).lower())
    return html.replace("__UI_LANGUAGE__", settings.ui_language)

"""Parse Jekyll posts and split them into chunks by heading."""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

BLOG_URL = "https://eduardotelaya.com"
MAX_CHUNK_CHARS = 1200

FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)
TITLE_HEADING = re.compile(r"\s*#\s+(.+)")
HEADING = re.compile(r"^#{1,6}\s+(.+?)[\s#:]*$")
STYLE_BLOCK = re.compile(r"<style.*?</style>", re.DOTALL)
EMBED_TAGS = re.compile(r"</?(?:div|iframe)\b[^>]*>")
KRAMDOWN_ATTRIBUTES = re.compile(r"^\{:.*\}$", re.MULTILINE)


@dataclass(frozen=True)
class Post:
    title: str
    url: str
    language: str
    published_at: str
    body: str


@dataclass(frozen=True)
class Chunk:
    section: str
    content: str


def parse_post(path: Path) -> Post:
    match = FRONT_MATTER.match(path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{path.name} has no front matter")
    meta = yaml.safe_load(match[1])
    # Like Jekyll, fall back to the date in the filename.
    published_at = str(meta.get("date", path.stem))[:10]
    # Like the blog, prefer a heading at the top of the post over the front matter title.
    heading = TITLE_HEADING.match(match[2])
    return Post(
        title=heading[1].strip() if heading else meta["title"],
        url=BLOG_URL + build_path(path, meta, published_at),
        language="es" if str(meta["language"]).startswith("es") else "en",
        published_at=published_at,
        body=clean_markup(match[2]),
    )


def build_path(path: Path, meta: dict, published_at: str) -> str:
    """Follow the blog's permalink: /blog/:categories/:year-:month-:day-:title/"""
    if "permalink" in meta:
        return meta["permalink"]
    categories = "/".join(str(category).lower() for category in meta["categories"])
    slug = path.stem[len("YYYY-MM-DD-") :]
    return f"/blog/{categories}/{published_at}-{slug}/"


def clean_markup(body: str) -> str:
    """Remove video embeds and styling, which add noise to the embeddings."""
    for pattern in (STYLE_BLOCK, EMBED_TAGS, KRAMDOWN_ATTRIBUTES):
        body = pattern.sub("", body)
    return body


def chunk_by_heading(body: str) -> list[Chunk]:
    """Start a chunk at each heading, and split long sections between paragraphs."""
    chunks: list[Chunk] = []
    section = ""
    lines: list[str] = []
    in_code = False

    def close_chunk() -> None:
        content = "\n".join(lines).strip()
        if content:
            chunks.append(Chunk(section, content))
        lines.clear()

    for line in body.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
        heading = None if in_code else HEADING.match(line)
        if heading:
            close_chunk()
            section = heading[1].replace("*", "")
            continue
        is_paragraph_end = not in_code and not line.strip()
        if is_paragraph_end and sum(map(len, lines)) >= MAX_CHUNK_CHARS:
            close_chunk()
            continue
        lines.append(line)

    close_chunk()
    return chunks

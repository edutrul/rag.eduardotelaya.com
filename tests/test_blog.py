from app.blog import MAX_CHUNK_CHARS, chunk_by_heading, parse_post

POST = """---
title: "Hola RAG"
date: 2026-01-02
language: es
categories:
  - arte
  - desarrollo-personal
---
<div><iframe src="https://example.com"></iframe></div>

Texto inicial.
"""


def test_post_url_uses_the_front_matter_date(tmp_path):
    path = tmp_path / "2025-12-31-hola-rag.md"
    path.write_text(POST, encoding="utf-8")
    post = parse_post(path)
    assert post.url == (
        "https://eduardotelaya.com/blog/arte/desarrollo-personal/2026-01-02-hola-rag/"
    )
    assert post.language == "es"
    assert post.body.strip() == "Texto inicial."


def test_permalink_overrides_the_generated_url(tmp_path):
    path = tmp_path / "2026-01-02-hola-rag.md"
    path.write_text(POST.replace("language: es", "language: es\npermalink: /hola/"))
    assert parse_post(path).url == "https://eduardotelaya.com/hola/"


def test_top_heading_replaces_the_front_matter_title(tmp_path):
    path = tmp_path / "2026-01-02-hola-rag.md"
    path.write_text(POST.replace("</div>\n", "</div>\n\n## Sección\n"), encoding="utf-8")
    assert parse_post(path).title == "Hola RAG"
    path.write_text("---\ntitle: TEST\nlanguage: es\ncategories: [arte]\n---\n\n# Hola\n\nTexto")
    assert parse_post(path).title == "Hola"


def test_each_heading_starts_a_chunk():
    chunks = chunk_by_heading("Intro\n\n## Uno:\nA\n\n## Dos\nB")
    assert [(c.section, c.content) for c in chunks] == [("", "Intro"), ("Uno", "A"), ("Dos", "B")]


def test_comments_in_code_are_not_headings():
    chunks = chunk_by_heading("## Setup\n```bash\n# install\nmake\n```")
    assert len(chunks) == 1
    assert "# install" in chunks[0].content


def test_long_sections_are_split_between_paragraphs():
    paragraph = "x" * MAX_CHUNK_CHARS
    chunks = chunk_by_heading(f"## Largo\n{paragraph}\n\n{paragraph}")
    assert [c.section for c in chunks] == ["Largo", "Largo"]

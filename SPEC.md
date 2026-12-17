# RAG over eduardotelaya.com

Answer questions using Eduardo Telaya's blog posts, and compare two approaches:
Traditional RAG (a fixed pipeline) and Agentic RAG (the model decides what to search).

## Architecture

```
Jekyll posts -> ingestion -> PostgreSQL + pgvector
                               |
                         search_blogs(query)
                          /            \
            retrieve -> generate    agent <-> tools
                 POST /rag         POST /agentic-rag
```

- **Models:** Qwen for chat and Qwen3 Embedding for vectors, both served by Ollama.
- **Retrieval:** exact cosine distance for semantic search, and PostgreSQL full-text
  search for lexical search. There is no approximate index: the blog is small enough to
  scan every chunk.
- **Database:** SQLAlchemy describes the table and builds the queries. Alembic keeps its versions.
- **Tracing:** LangSmith records each node, model call and tool call.

## API

`POST /rag` and `POST /agentic-rag` accept the same request:

```json
{ "question": "¿Cómo configuro Apache Solr con DDEV?" }
```

Both return the answer, the posts it cites and the searches that were made. Numbers in the
answer, such as `[1]`, match the references. If the model cites nothing, the references are
the posts it was given.

```json
{
  "answer": "...",
  "references": [{ "number": 1, "title": "...", "url": "https://eduardotelaya.com/blog/..." }],
  "searches": ["..."]
}
```

`POST /evaluated-rag` adds a judge to Traditional RAG. It also returns the verdict (`approved`,
`retry` or `insufficient_evidence`), its feedback and the number of corrections, up to three.
An answer that is never approved is replaced by a "not covered" message. The judge uses the
same model as the writer, so it is a separate check but not a fully independent one.

`POST /adaptive-rag` lets a router choose Traditional or Agentic RAG, and returns the chosen
`strategy`.

`GET /search?q=...&strategy=semantic|lexical` returns the matching chunks. Semantic results
include cosine distance and cosine similarity. Chunks below 0.4 similarity are left out.

`GET /health` returns 200 when PostgreSQL and both models are available, or 503.

## Language

Posts are in Spanish and English. Answers follow the language of the question.
`UI_LANGUAGE` sets the interface text (`es` or `en`).

## Demo questions

1. ¿Cómo configuro Apache Solr con DDEV?
2. ¿Qué es el chunking y por qué importa en RAG?
3. ¿Cómo configuro PHPUnit en Drupal y cómo activo Xdebug en PhpStorm? (two searches)
4. ¿Cuál es la capital de Australia? (not in the blog: the app should say so)

## Out of scope

Approximate vector indexes, user accounts, an admin panel and paid model providers.

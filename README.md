# rag.eduardotelaya.com

Traditional and Agentic RAG over the posts of [eduardotelaya.com](https://eduardotelaya.com),
built with FastAPI, LangGraph, PostgreSQL with pgvector, and Qwen.

See [SPEC.md](SPEC.md) for the architecture and API. Work is tracked in
[edutrul/edutrul](https://github.com/edutrul/edutrul/issues).

## Run locally

Requires [uv](https://docs.astral.sh/uv/), Docker and [Ollama](https://ollama.com).

```bash
ollama pull qwen3:8b
ollama pull qwen3-embedding:0.6b
cp env.template .env        # then add your LangSmith API key (optional)
docker compose up -d --wait

# Export the published posts from the blog repository, then load them
mkdir -p data
git -C ../eduardotelaya.com archive origin/main _posts | tar -x -C data
uv run python -m app.ingest data/_posts

uv run uvicorn app.main:app --reload --port 8010
```

Run the export and ingest commands again whenever the blog changes.

Open http://localhost:8010. Check that everything is ready at http://localhost:8010/health.

## Test

```bash
uv run pytest
uv run ruff check .
```

## Deploy

The online demo runs `compose.prod.yaml` behind Caddy, with a smaller model. It needs a
`prod.env` file with `POSTGRES_PASSWORD`, `BLOG_POSTS_DIR` and, for tracing, `LANGSMITH_API_KEY`.

```bash
docker compose --env-file prod.env -f compose.prod.yaml up -d --build
docker compose --env-file prod.env -f compose.prod.yaml exec ollama ollama pull qwen3:1.7b
docker compose --env-file prod.env -f compose.prod.yaml exec ollama ollama pull qwen3-embedding:0.6b
docker compose --env-file prod.env -f compose.prod.yaml exec app python -m app.ingest /posts
```

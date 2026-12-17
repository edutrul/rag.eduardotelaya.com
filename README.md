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
uv run alembic upgrade head
uv run python -m app.ingestion data/_posts

uv run uvicorn app.main:app --reload --port 8010
```

Run the export and ingestion commands again whenever the blog changes. Only new and edited posts
are loaded, and deleted ones are removed.

Open http://localhost:8010. Check that everything is ready at http://localhost:8010/health.

## Project structure

```text
app/
├── api/           HTTP endpoints, request limits and health check
├── workflow/
│   ├── state.py   The data that moves between nodes
│   ├── nodes/     One step each: retrieve, generate, evaluate, agent, strategy
│   └── graphs/    How the steps connect: traditional, agentic, evaluated, adaptive
├── services/      What the steps do: search, write, judge, route, cite
├── tools/         What the agent can call
├── prompts/       The instructions for each model call
├── persistence/   Tables, connection and queries (SQLAlchemy)
├── ingestion/     Read, split and store the posts
└── static/        The demo page
evaluation/        Questions and scores for LangSmith
migrations/        Database versions (Alembic)
```

A question travels `api -> graph -> node -> service -> query -> PostgreSQL`. Nodes know nothing
about SQL, and queries know nothing about LangGraph.

## Change the database

Edit `app/persistence/models.py`, let Alembic propose the migration, and review it before applying:

```bash
uv run alembic revision --autogenerate -m "Describe the change"
uv run alembic upgrade head
```

The vector size depends on the embedding model, so a new model needs an entry in
`EMBEDDING_PROFILES` (`app/config.py`) and its own empty database.

## Test

```bash
uv run pytest
uv run ruff check .
```

## Evaluate

```bash
uv run python -W ignore -m evaluation
```

This runs Traditional RAG, Agentic RAG and the router on the same 12 questions and saves the
results in LangSmith. It needs `LANGSMITH_API_KEY`. The `faithful` score comes from Qwen judging
its own answers, so use it to compare versions and not as an absolute grade.

## Deploy

`compose.prod.yaml` runs the online demo behind Caddy, on a server with no GPU. It shares
medDiscover's Ollama and its two small models, so it only offers Traditional RAG, sends two sources
per question and caches answers. Expect about 5 to 20 seconds for a new question.

Create `prod.env` with `POSTGRES_PASSWORD`, `BLOG_POSTS_DIR` and, for tracing, `LANGSMITH_API_KEY`.

```bash
docker compose --env-file prod.env -f compose.prod.yaml up -d --build
docker compose --env-file prod.env -f compose.prod.yaml exec app alembic upgrade head
docker compose --env-file prod.env -f compose.prod.yaml exec app python -m app.ingestion /posts
docker compose --env-file prod.env -f compose.prod.yaml restart app  # Clears the cached answers.
```

The first load keeps the shared Ollama busy for several minutes. Later ones only process changes.

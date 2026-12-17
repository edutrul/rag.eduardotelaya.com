# rag.eduardotelaya.com

Traditional and Agentic RAG over the posts of [eduardotelaya.com](https://eduardotelaya.com),
built with FastAPI, LangGraph, PostgreSQL with pgvector, and Qwen.

See [SPEC.md](SPEC.md) for the architecture and API. Work is tracked in
[edutrul/edutrul](https://github.com/edutrul/edutrul/issues).

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/architecture-dark.svg">
  <img alt="Readers ask from the demo page or the blog search. FastAPI sends the question to a LangGraph workflow, whose services use Ollama and PostgreSQL with pgvector. Ingestion loads the blog posts, and LangSmith records traces." src="docs/diagrams/architecture-light.svg">
</picture>

[Open it full screen](https://rag.eduardotelaya.com/static/diagrams/architecture.html)

## Strategies

**Traditional RAG** follows a fixed path and always searches once.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/classic-dark.svg">
  <img alt="The question is embedded, PostgreSQL returns the five closest chunks, and the model writes an answer from them." src="docs/diagrams/classic-light.svg">
</picture>

[Open it full screen](https://rag.eduardotelaya.com/static/diagrams/classic.html)

**Agentic RAG** lets the model choose the next step: search again, or answer.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/agentic-dark.svg">
  <img alt="The agent decides whether it has enough to answer. If not, it calls the search tool, up to three rounds." src="docs/diagrams/agentic-light.svg">
</picture>

[Open it full screen](https://rag.eduardotelaya.com/static/diagrams/agentic.html)

**Adaptive RAG** lets a router choose one of the two for each question.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/strategies-dark.svg">
  <img alt="A router sends questions about one topic to retrieve and generate, and questions about several topics to an agent that can call the search tool up to three rounds." src="docs/diagrams/strategies-light.svg">
</picture>

[Open it full screen](https://rag.eduardotelaya.com/static/diagrams/strategies.html)

**RAG + Judge** checks each answer against its sources before showing it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/judge-dark.svg">
  <img alt="After retrieve and generate, the judge approves the answer, asks for a new one up to three times, or refuses when the sources are not enough." src="docs/diagrams/judge-light.svg">
</picture>

[Open it full screen](https://rag.eduardotelaya.com/static/diagrams/judge.html)

For talks in Spanish, `/static/diagrams/es/index.html` shows all of them in one page. Switch with
the tabs or the keys 1 to 5, and press E to see each one with a real question. Click a box for details.

To change a diagram, edit its JSON in `docs/diagrams/` and render it with
[Trazo](https://github.com/heidenber/trazo): `trazo make docs/diagrams/judge.json`. Its Export menu
creates the SVG files. Spanish versions are in `docs/diagrams/es/`.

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

## See the graphs run

```bash
uv run langgraph dev
```

This opens LangGraph Studio with the four graphs in `langgraph.json`, where each node lights up as it
runs. Use Chrome and sign in to LangSmith. Every run, from Studio or from the demo page, also saves
its trace in the `rag` project of LangSmith.

## See the vector search in DBeaver

```bash
uv run python -m demo "¿Cómo configuro Apache Solr con DDEV?"
```

This saves the question's vector in `demo.question` and brings DBeaver to the front (macOS only).
The first time, connect DBeaver to `localhost`, port `55433`, with the database, user and password in
`compose.yaml`, and paste `demo/classic_rag.sql` into a new script of that connection. It ranks the
chunks by cosine distance, so run it again after each question.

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

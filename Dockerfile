FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY app app
COPY migrations migrations
COPY alembic.ini ./
ENV PATH="/srv/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER nobody
# Only the reverse proxy can reach this port, so its client IP header is trusted.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--forwarded-allow-ips", "*"]

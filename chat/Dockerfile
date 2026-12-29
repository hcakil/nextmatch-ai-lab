# The chat service. Build from the repository root, because the image needs agent/ and data/synthetic/:
#
#   docker build -f chat/Dockerfile -t program-fit-chat .
#   docker run --rm -p 8000:8000 -e GEMINI_API_KEY=... program-fit-chat
#
# The image holds no key and no .env file: the key is given when the container starts.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.3 /uv /usr/local/bin/uv

# Do not run as root.
RUN useradd --create-home app && mkdir /app && chown app /app
USER app

# Same folder layout as the repository: chat/ finds agent/ and review/ at ../agent and ../review and the catalog in data/synthetic/.
WORKDIR /app
COPY --chown=app agent/pyproject.toml agent/pyproject.toml
COPY --chown=app agent/src agent/src
COPY --chown=app review/pyproject.toml review/pyproject.toml
COPY --chown=app review/src review/src
COPY --chown=app chat/pyproject.toml chat/uv.lock chat/
COPY --chown=app chat/src chat/src
COPY --chown=app data/synthetic data/synthetic
COPY --chown=app docs/img/process-a-agent-run.svg docs/img/process-b-mcp.svg docs/img/

# Locked install without test tools. The environment lives in /app/chat/.venv.
WORKDIR /app/chat
ENV UV_NO_CACHE=1
RUN uv sync --locked --no-dev

ENV PATH="/app/chat/.venv/bin:$PATH"
EXPOSE 8000

# /health makes no model call, so this works without a key.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

# One worker: the sessions live in this process's memory.
CMD ["python", "-m", "chat", "--host", "0.0.0.0", "--port", "8000"]

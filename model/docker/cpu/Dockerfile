FROM python:3.11.18-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1

COPY --from=ghcr.io/astral-sh/uv:0.9.26@sha256:9a23023be68b2ed09750ae636228e903a54a05ea56ed03a934d00fe9fbeded4b /uv /uvx /usr/local/bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_CACHE_DIR=/tmp/uv-cache \
    PATH=/opt/venv/bin:$PATH

WORKDIR /workspace/model
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --group dev --no-cache \
    && useradd --create-home --uid 10001 researcher \
    && mkdir -p /workspace/data/raw /workspace/data/processed /workspace/data/embeddings /workspace/model/artifacts \
    && chown -R researcher:researcher /workspace

COPY --chown=researcher:researcher src/ ./src/
COPY --chown=researcher:researcher notebooks/ ./notebooks/
COPY --chown=researcher:researcher scripts/ ./scripts/
COPY --chown=researcher:researcher configs/ ./configs/
COPY --chown=researcher:researcher tests/ ./tests/

USER researcher
CMD ["python", "--version"]

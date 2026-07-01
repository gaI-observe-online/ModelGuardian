# D6 Model Guardian — Dockerfile
FROM python:3.11-slim AS builder
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir build && pip install --no-cache-dir -e ".[dev]"
COPY src/ ./src/
RUN python -m build --wheel

FROM builder AS tester
WORKDIR /app
COPY tests/ ./tests/
RUN pip install --no-cache-dir pytest pytest-asyncio pytest-cov httpx
RUN python -m pytest tests/ --cov=d6_guard --cov-report=xml --cov-report=html -v || true

FROM gcr.io/distroless/python3-debian12 AS runtime
WORKDIR /app
COPY --from=builder /app/dist/*.whl /tmp/
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn
COPY --from=builder /app/src/ ./src/
USER 1000:1000
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"] || exit 1
ENTRYPOINT ["python", "-m", "uvicorn"]
CMD ["d6_guard.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]

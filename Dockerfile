FROM python:3.11-slim AS base

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src/ ./src/

RUN pip install --no-cache-dir -e .

COPY examples/ ./examples/
COPY docs/ ./docs/

ENTRYPOINT ["transform"]
CMD ["--help"]

FROM python:3.11-slim AS base

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml constraints.txt ./
COPY app ./app
COPY tests ./tests

RUN pip install --no-cache-dir -c constraints.txt -e ".[dev]"

RUN useradd --uid 10001 --no-create-home app \
    && mkdir -p /app/db_data && chown app /app/db_data
USER app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

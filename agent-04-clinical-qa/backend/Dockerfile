FROM python:3.11-slim AS base

WORKDIR /app

# curl for the compose healthcheck; the rest are WeasyPrint's system dependencies
# (HTML->PDF rendering needs Pango/Cairo/GDK-Pixbuf, not just the pip package).
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libcairo2 \
    libffi-dev \
    shared-mime-info \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY app ./app
COPY tests ./tests

RUN pip install --no-cache-dir -e ".[dev]"

RUN mkdir -p /app/db_data

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# Build stage — build context is the repository root
#   docker build -f backend/Dockerfile .
# Use Debian's matching Python builder for package compilation. The DHI dev
# image's APT repositories can expose incompatible Debian/DHI package versions.
FROM python:3.11-slim-trixie AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends build-essential gcc libpq-dev && rm -rf /var/lib/apt/lists/*

# Copy pinned lock file
COPY backend/requirements.lock.txt ./

# Install pinned dependencies into a staging prefix
RUN pip install --no-cache-dir --prefix=/install -r requirements.lock.txt


# Production stage
FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies (libpq for asyncpg/psycopg2)
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 ca-certificates && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from the builder stage
COPY --from=builder /install/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /install/bin /usr/local/bin

# Copy application code
COPY --chown=65532:65532 backend/app ./app
COPY --chown=65532:65532 backend/alembic ./alembic
COPY --chown=65532:65532 backend/alembic.ini ./

# Bundle repository AI agents so the image runs without a bind mount
COPY --chown=65532:65532 ai /ai
ENV PYTHONPATH=/ai

EXPOSE 8000

STOPSIGNAL SIGTERM

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 CMD ["python3", "-c", "import http.client; conn = http.client.HTTPConnection('localhost', 8000); conn.request('GET', '/health'); exit(0 if conn.getresponse().status == 200 else 1)"]

CMD ["python3", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

# Build stage — build context is the repository root
#   docker build -f backend/Dockerfile .
FROM dhi.io/python:3.11.16-debian13-dev AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends build-essential gcc libpq-dev && rm -rf /var/lib/apt/lists/*

# Copy pinned lock file
COPY backend/requirements.lock.txt ./

# Install pinned dependencies into a staging prefix
RUN pip install --no-cache-dir --prefix=/install -r requirements.lock.txt


# Production stage
FROM dhi.io/python:3.11.16-debian13

WORKDIR /app

# Copy installed Python packages and console scripts
COPY --from=builder /install/lib/python3.11/site-packages /usr/lib/python3.11/site-packages
COPY --from=builder /install/bin /usr/local/bin

# Copy application code
COPY backend/app ./app
COPY backend/alembic ./alembic
COPY backend/alembic.ini ./

# Bundle repository AI agents so the image runs without a bind mount
COPY ai /ai
ENV PYTHONPATH=/ai:${PYTHONPATH}

# Drop root privileges inside the runtime container
RUN groupadd --system --gid 1001 appuser \
  && useradd --system --uid 1001 --gid appuser --home /app --shell /sbin/nologin appuser \
  && chown -R appuser:appuser /app /ai

USER appuser

EXPOSE 8000

STOPSIGNAL SIGTERM

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 CMD ["python", "-c", "import http.client; conn = http.client.HTTPConnection('localhost', 8000); conn.request('GET', '/health'); exit(0 if conn.getresponse().status == 200 else 1)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

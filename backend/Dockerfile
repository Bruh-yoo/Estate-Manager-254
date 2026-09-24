# Build stage
FROM dhi.io/python:3.11.16-debian13-dev AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends build-essential gcc libpq-dev && rm -rf /var/lib/apt/lists/*

# Copy pinned lock file
COPY requirements.lock.txt ./

# Install pinned dependencies into a staging prefix
RUN pip install --no-cache-dir --prefix=/install -r requirements.lock.txt


# Production stage
FROM dhi.io/python:3.11.16-debian13

WORKDIR /app

# Copy installed Python packages and console scripts
COPY --from=builder /install/lib/python3.11/site-packages /usr/lib/python3.11/site-packages
COPY --from=builder /install/bin /usr/local/bin

# Copy application code
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./

EXPOSE 8000

STOPSIGNAL SIGTERM

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 CMD ["python", "-c", "import http.client; conn = http.client.HTTPConnection('localhost', 8000); conn.request('GET', '/health'); exit(0 if conn.getresponse().status == 200 else 1)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

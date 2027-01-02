# Build stage — build context is the repository root
#   docker build -f backend/Dockerfile .
FROM python:3.11-slim-trixie AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends build-essential gcc libpq-dev && rm -rf /var/lib/apt/lists/*

# Copy pinned lock file
COPY backend/requirements.lock.txt ./

# Install pinned dependencies into a staging prefix
RUN pip install --no-cache-dir --prefix=/install -r requirements.lock.txt


# Production stage — pull patched Debian 13 (trixie) security updates
FROM python:3.11-slim-trixie

WORKDIR /app

# Upgrade base OS libraries (glibc, expat, openssl) and remove build/packaging tools in runtime
RUN apt-get update \
  && apt-get upgrade -y --no-install-recommends \
  && apt-get install -y --no-install-recommends libpq5 ca-certificates \
  && rm -rf /var/lib/apt/lists/* \
  && python3 -m pip uninstall -y pip setuptools wheel \
  && rm -rf /usr/local/lib/python3.11/ensurepip \
  && groupadd --system --gid 65532 appuser \
  && useradd --system --uid 65532 --gid appuser --home /app --shell /usr/sbin/nologin appuser

# Copy installed Python packages and console scripts (including alembic)
COPY --from=builder /install/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /install/bin /usr/local/bin

# Copy application code
COPY --chown=65532:65532 backend/app ./app
COPY --chown=65532:65532 backend/alembic ./alembic
COPY --chown=65532:65532 backend/alembic.ini ./
COPY --chown=65532:65532 excel ./excel

# Bundle repository AI agents so the image runs without a bind mount
COPY --chown=65532:65532 ai /ai
ENV PYTHONPATH=/ai

USER 65532:65532

EXPOSE 8000

STOPSIGNAL SIGTERM

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 CMD ["python3", "-c", "import http.client; conn = http.client.HTTPConnection('localhost', 8000); conn.request('GET', '/health'); exit(0 if conn.getresponse().status == 200 else 1)"]

CMD ["python3", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

# CD Secrets Checklist

This document lists every secret the CI/CD pipeline needs, who must configure it, and how. **This is a handoff for a human with repository-admin access** — the secrets themselves cannot be configured from code.

## Required Secrets

Configure these in **GitHub → Settings → Secrets and variables → Actions** for the repository.

| Secret | Purpose | Required By | Notes |
|--------|---------|-------------|-------|
| `SSH_HOST` | Production server hostname/IP | `deploy` job (cd.yml, ci.yml) | The deploy **fails loudly** if missing — it never silently skips. |
| `SSH_KEY` | Private key for SSH access to production | `deploy` job | Must be the **private** key. Store as a single-line secret (newlines are preserved by GitHub). |
| `SSH_USER` | SSH username on the production server | `deploy` job | e.g. `deploy` or `ubuntu`. |
| `DATABASE_URL` | Production database connection string | `deploy` job (migrations) | Accepts `postgresql://...` or `postgresql+asyncpg://...` (e.g. Supabase pooler URI with `?sslmode=require` or `?ssl=require`). |
| `DIRECT_URL` | Optional direct/session-pooler DB URL (`:5432`) | Host `/etc/estate-manager/backend.env` | Used automatically by `alembic upgrade head` if `DATABASE_URL` uses Supabase transaction pooling (`:6543`). |
| `GITHUB_TOKEN` | Automatically provided by GitHub | `build-and-push`, `deploy` | No action needed — auto-injected. |

## Required on the production host (not injected by CD)

CD merges `DATABASE_URL` into `/tmp/estate-backend.env` from a copy of:

**`/etc/estate-manager/backend.env`** (mode `600`, owned by deploy user)

That file **must** include at least:

| Variable | Notes |
|----------|-------|
| `SECRET_KEY` | ≥32 chars, non-placeholder |
| `JWT_SECRET_KEY` | ≥32 chars |
| `JWT_PRIVATE_KEY` / `JWT_PUBLIC_KEY` | RS256 PEM content (`\n`-escaped OK) |
| `JWT_KEY_ID` | Key ID (`kid`) emitted in JWT headers for key rotation |
| `MFA_ENCRYPTION_KEY` | Dedicated secret for Fernet TOTP seed encryption at rest |
| `REDIS_URL` | Reachable Redis for sessions / Celery / blacklist |
| `TRUSTED_PROXY_CIDRS` | Reverse-proxy CIDRs allowed to supply `X-Forwarded-For` |
| `MPESA_CALLBACK_ALLOWED_IPS` | Safaricom Daraja callback IP/CIDR allowlist |
| `MPESA_CALLBACK_TOKEN` | Shared callback verification token for `/payments/mpesa/callback` |
| `BACKEND_CORS_ORIGINS` | JSON list or comma origins for the real HTTPS frontend |
| `FRONTEND_URL` | Public site URL (password-reset links) |
| `ENVIRONMENT=production` | Auto-appended by CD if missing |
| `DEBUG=false` | Auto-appended by CD if missing |

Also run Redis, Celery worker/beat, frontend, and TLS proxy on the host — CD currently deploys **backend only**.

## Optional / Recommended

| Secret | Purpose | Notes |
|--------|---------|-------|
| `SENTRY_DSN` | Error tracking | Referenced in `app/core/config.py`; not required for deploy. |
| Container registry credentials | If using a private registry other than GHCR | Currently using `ghcr.io` with `GITHUB_TOKEN` — no extra secret needed. |
| Scanning-tool tokens | If using a hosted SAST/SCA service | Currently using local `bandit`/`pip-audit`/`trivy` — no token needed. |

## How to Configure

1. Go to **GitHub → your repo → Settings → Secrets and variables → Actions**.
2. Click **New repository secret**.
3. Add each secret from the table above.
4. Verify the `deploy` job in `.github/workflows/cd.yml` now passes the "Verify required secrets are present" step.

## Verification

- With secrets **unset**, a push to `main` should **fail** the `deploy` job with a clear message naming the missing secret(s) — it must **not** report green while skipping the deploy.
- With secrets **set**, a push to `main` runs: validate → build → scan → deploy → health check → rollback-on-failure → notify.

## Rotation

See `SECRETS_ROTATION_CHECKLIST.md` for the rotation procedure. Rotate `SSH_KEY` and `DATABASE_URL` on any suspected compromise or per your org's policy.
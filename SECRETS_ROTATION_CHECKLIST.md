# SECRETS ROTATION CHECKLIST
**Finding:** F-01 — Dev secrets committed to git in `.env.development`
**Status:** ⚠️ REQUIRES HUMAN ACTION — secrets cannot be rotated by an automated tool
**Date Generated:** 2026-08-04

---

## Why This Is Required

`.env.development` was tracked in git (commit `02a496e`) and contained the values listed below.
Even though the file has now been removed from tracking, the values exist in git history.
Anyone with a clone of this repository — past or present — can recover them with `git show 02a496e:.env.development`.

**All values below must be treated as compromised and rotated before production deployment.**

---

## History Scrub (MUST be done before any public push)

`git-filter-repo` and BFG are not available in the current environment.
This step requires a human with repo admin access.

```bash
# Install git-filter-repo (https://github.com/newren/git-filter-repo)
pip install git-filter-repo

# From a FRESH clone (not your working copy):
git clone --mirror https://github.com/Bruh-yoo/Estate-Manager-254.git estate-manager-mirror
cd estate-manager-mirror

# Remove the file from all history
git filter-repo --path .env.development --invert-paths

# Force-push all refs
git push --force --all
git push --force --tags
```

**Coordinate with all contributors** — every existing clone will be diverged after the force-push
and must be re-cloned or rebased. GitHub's "cached views" may also need clearing via support.

---

## Credentials to Rotate

### 1. JWT / Application Secrets
| Variable | Current (compromised) value | Where to rotate | Notes |
|----------|-----------------------------|-----------------|-------|
| `SECRET_KEY` | `dev-secret-key-do-not-use-in-production` | Generate new: `python -c "import secrets; print(secrets.token_hex(32))"` | Set in CI/CD secrets and production env. Never commit. |
| `JWT_SECRET_KEY` | `dev-jwt-secret-key-do-not-use-in-production` | Same as above | All existing JWTs signed with this key become invalid on rotation — users will be logged out. |

### 2. Database
| Variable | Current (compromised) value | Where to rotate | Notes |
|----------|-----------------------------|-----------------|-------|
| `POSTGRES_PASSWORD` | `estate_password` | PostgreSQL `ALTER USER estate_user PASSWORD 'new_password';` | Update `DATABASE_URL` in all environments simultaneously. |
| `DATABASE_URL` | contains `estate_password` | Derived from above | Update after rotating `POSTGRES_PASSWORD`. |

### 3. MinIO Object Storage
| Variable | Current (compromised) value | Where to rotate | Notes |
|----------|-----------------------------|-----------------|-------|
| `MINIO_ROOT_USER` | `minioadmin` | MinIO admin console → Identity → Users | Default MinIO admin username — change immediately if MinIO is internet-accessible. |
| `MINIO_ROOT_PASSWORD` | `minioadmin123` | MinIO admin console → Identity → Users | Rotate and update in all deployment configs. |

### 4. AI / OpenAI
| Variable | Current (compromised) value | Where to rotate | Notes |
|----------|-----------------------------|-----------------|-------|
| `OPENAI_API_KEY` | `dev-openai-key` | https://platform.openai.com/api-keys | This appears to be a placeholder string, not a real key. Verify no real key was ever committed. If a real key was used, revoke it at the OpenAI dashboard. |

### 5. Twilio (SMS)
| Variable | Current (compromised) value | Where to rotate | Notes |
|----------|-----------------------------|-----------------|-------|
| `TWILIO_ACCOUNT_SID` | `test-account-sid` | Twilio Console → Account → API Keys | Placeholder value — verify no real SID was committed. |
| `TWILIO_AUTH_TOKEN` | `test-auth-token` | Twilio Console → Account → Auth Tokens | If real, rotate at https://console.twilio.com |

### 6. WhatsApp Business API
| Variable | Current (compromised) value | Where to rotate | Notes |
|----------|-----------------------------|-----------------|-------|
| `WHATSAPP_TOKEN` | `dev-token` | Meta Business Suite → WhatsApp → API Setup | Placeholder — verify no real token was committed. |
| `WHATSAPP_PHONE_ID` | `dev-phone-id` | Meta Business Suite | Not a secret per se, but rotate the token above. |

### 7. M-Pesa (Safaricom Daraja)
| Variable | Current (compromised) value | Where to rotate | Notes |
|----------|-----------------------------|-----------------|-------|
| `MPESA_CONSUMER_KEY` | `dev-consumer-key` | Safaricom Developer Portal → App → Reset Keys | Placeholder — verify no real key was committed. |
| `MPESA_CONSUMER_SECRET` | `dev-consumer-secret` | Same as above | |
| `MPESA_PASSKEY` | `dev-passkey` | Safaricom Developer Portal | |

### 8. QuickBooks
| Variable | Current (compromised) value | Where to rotate | Notes |
|----------|-----------------------------|-----------------|-------|
| `QUICKBOOKS_CLIENT_ID` | `dev-client-id` | Intuit Developer Portal → App → Keys | Placeholder — verify. |
| `QUICKBOOKS_CLIENT_SECRET` | `dev-client-secret` | Intuit Developer Portal → App → Keys | If real, rotate immediately. |

---

## After Rotation

1. Store all new values in your secrets manager (AWS Secrets Manager, HashiCorp Vault, GitHub Actions Secrets, etc.) — never in a committed file.
2. Update `docker-compose.yml` to source secrets from environment variables (already done for `SECRET_KEY` and `JWT_SECRET_KEY` via `${VAR:?required}` syntax).
3. Update CI/CD pipeline secrets in GitHub repository settings.
4. Verify the application starts cleanly with the new values before marking this finding closed.
5. Confirm git history scrub has been completed and force-push has been coordinated with all contributors.

---

## Verification (after rotation and scrub)

```bash
# Should return no output
git grep "dev-secret-key\|dev-jwt-secret\|minioadmin\|estate_password" -- $(git ls-files)

# Should return no output
git ls-files | grep "\.env\.development$"

# Confirm file is ignored
echo "test" > .env.development && git status .env.development
# Expected: .env.development should appear as "untracked" (ignored), not staged
```

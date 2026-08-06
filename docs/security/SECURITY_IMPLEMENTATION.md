# Enterprise Security Implementation Guide

## Overview
This document outlines the Zero Trust and Defense-in-Depth security measures implemented in the Estate Manager platform.

## 1. Identity & Access Management (IAM)
### Multi-Factor Authentication (MFA)
- **TOTP**: Time-based One-Time Password implemented via `pyotp`.
- **Mandatory Enforcement**: MFA is required for privileged roles (`superadmin`, `admin`, `finance`, `board`, `security`).
- **Passkeys**: WebAuthn/FIDO2 support scaffolded for phishing-resistant auth.
- **Recovery**: Alphanumeric backup codes generated during enrollment.

### Role-Based Access Control (RBAC)
- Fine-grained permissions enforced at the API level via `require_roles` and `require_permissions` dependencies.
- Roles and permissions are embedded in asymmetric JWT claims.

## 2. Session Security
### Asymmetric JWT (RS256)
- Tokens are signed with an RSA-2048 private key and verified with a public key.
- Claims include `jti` (JWT ID), `iss` (Issuer), and `aud` (Audience) to prevent replay and spoofing.

### Refresh Token Rotation (RTR)
- Every time a refresh token is used, it is invalidated, and a new pair is issued.
- If a refresh token is reused, all sessions for that user are immediately revoked (threat detection).

### Redis-Backed Revocation
- Real-time token blacklisting for logouts and breach mitigation.

## 3. API & Header Hardening
### Security Headers
- **CSP**: Strict Content Security Policy preventing unauthorized script execution.
- **HSTS**: Forced HTTPS with sub-domain preload.
- **CORS**: Restricted to authenticated origins.
- **Permissions-Policy**: Restricts browser features (camera, mic) to same-origin.

### Rate Limiting
- Enforced on sensitive endpoints (`/auth/login`, `/auth/register`) via `slowapi`.

## 4. Monitoring & Audit
### Enhanced Audit Logging
- Captures "before" and "after" state for all sensitive operations in `UserService`.
- Includes Request ID, IP Address, and User Agent for traceability.

### Threat Detection
- Logs failed login attempts and unauthorized resource access for SIEM ingestion.

## 5. Developer Guide
### Running Security Scans
Use the configured VS Code tasks to run:
- `Security: Bandit Scan`: SAST analysis.
- `Security: Dependency Audit`: Vulnerability check for packages.

### JWT Key Management
In production, `JWT_PRIVATE_KEY` and `JWT_PUBLIC_KEY` must be loaded from a secure vault (AWS Secrets Manager, GCP Secret Manager).

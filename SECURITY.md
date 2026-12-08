# Security Policy

## Supported Versions

| Version | Supported          | Security Updates |
| ------- | ------------------ | ---------------- |
| 1.0.x   | :white_check_mark: | Yes              |
| 0.2.x   | :white_check_mark: | Yes              |
| 0.1.x   | :white_check_mark: | Yes              |

## Reporting a Vulnerability

We take the security of Estate Manager seriously. If you discover a security vulnerability, please report it responsibly.

### Private Vulnerability Reporting

**Please do NOT report security vulnerabilities through public GitHub issues.**

Instead, please report them via one of the following methods:

1. **GitHub Security Advisory** (Preferred)
   - Use the "Report a Vulnerability" button in the Security tab of this repository
   - This allows for private discussion and coordinated disclosure

2. **Email**
   - Send details to: security@estatemanager.co.ke
   - Include "SECURITY VULNERABILITY" in the subject line

3. **Security Operations Center**
   - For urgent issues: soc@estatemanager.co.ke

### What to Include in Your Report

- Description of the vulnerability
- Steps to reproduce
- Potential impact assessment
- Suggested fix (if available)
- Your contact information

### Response Timeline

- **Initial Response**: Within 24 hours
- **Triage**: Within 72 hours
- **Fix Development**: Based on severity (Critical: 24h, High: 7d, Medium: 14d, Low: 30d)
- **Disclosure**: Coordinated with reporter

## Disclosure Policy

### Our Commitment

- We will investigate all reported vulnerabilities
- We will acknowledge receipt of your report
- We will provide regular updates on the status of fixes
- We will credit researchers who report valid vulnerabilities (unless anonymity is requested)
- We will not pursue legal action against good-faith security researchers

### Responsible Disclosure Timeline

1. **Day 0**: Vulnerability reported
2. **Day 1-3**: Initial triage and validation
3. **Day 3-30**: Fix development and testing
4. **Day 30-45**: Coordinated disclosure with release

## Data Protection Compliance

### Kenya Data Protection Act (2019)

Estate Manager complies with the Kenya Data Protection Act, 2019, which implements the principles of the General Data Protection Regulation (GDPR). Key compliance measures include:

- **Data Minimization**: Only collect data necessary for estate management
- **Purpose Limitation**: Data used only for stated purposes
- **Storage Limitation**: Data retained only as long as necessary
- **Integrity and Confidentiality**: Encryption and access controls
- **Accountability**: Audit logging and data protection impact assessments

### GDPR Considerations

For members and stakeholders in the EU, we implement:

- **Lawful Basis**: Contract performance and legitimate interests
- **Data Subject Rights**: Access, rectification, erasure, restriction, portability
- **Privacy by Design**: Built-in privacy controls
- **Data Processing Agreement**: Available for data controllers
- **Breach Notification**: 72-hour notification to supervisory authorities

### Security Controls

- **Authentication**: JWT-based with refresh tokens, MFA support
- **Authorization**: Role-Based Access Control (RBAC) with 15+ roles
- **CSRF Protection**: X-CSRF-Token header validation for state-changing operations
- **Encryption**: AES-256 for data at rest, TLS 1.3 for data in transit
- **Audit Logging**: All critical actions logged with immutable trail
- **Input Validation**: Sanitization to prevent injection attacks
- **Rate Limiting**: Protection against brute force and DoS attacks

## Security Best Practices

- Keep dependencies updated
- Use strong, unique passwords
- Enable MFA where available
- Report suspicious activity immediately
- Follow secure coding guidelines in `docs/standards/SECURITY_STANDARDS.md`

## Security Updates

Security updates are announced through:
- GitHub Security Advisories
- Release notes in CHANGELOG.md
- Email notifications to registered users

## Risk Register

### Remediated: ecdsa 0.19.2 timing side-channel (CVE-2024-23342 / PYSEC-2026-1325)

**Status:** Remediated — migrated JWT signing and verification from `python-jose` to `PyJWT[crypto]` + `cryptography`, and removed `python-jose`, `ecdsa`, and `rsa` from the dependency graph (`backend/requirements.txt`, `backend/pyproject.toml`, `backend/requirements.lock.txt`).

**Controls in place:**
- All JWT signing and verification uses `PyJWT` with asymmetric RS256/ES256 algorithms (`JWT_ALGORITHM = "RS256"`) and Key ID (`kid`) headers.
- Symmetric (`HS*`) and `none` algorithms are rejected by `Settings.validate_jwt_algorithm`.

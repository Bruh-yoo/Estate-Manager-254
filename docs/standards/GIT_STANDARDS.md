---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_standards:
  - "docs/standards/CODING_STANDARDS.md"
  - "commitlint.config.js"
---

# Git Standards

## Overview

This document defines the Git workflow and standards for the Estate Manager project. All contributors must follow these standards for branching, commits, and code review.

## Branching Strategy

### Branch Types

| Branch | Purpose | Base |
|--------|---------|------|
| `main` | Production-ready code | - |
| `develop` | Integration branch | - |
| `feature/*` | New features | `develop` |
| `fix/*` | Bug fixes | `develop` |
| `release/*` | Release preparation | `develop` |
| `hotfix/*` | Production hotfixes | `main` |

### Branch Naming Convention

```
feature/member-authentication
fix/payment-validation-error
hotfix/security-patch-cve-2024-1234
release/v1.0.0
```

### Branch Protection

- `main`: Require PR review, status checks, no force push
- `develop`: Require PR review, status checks
- All branches: Require linear history

## Commit Convention

### Format

Follow conventional commits as defined in `commitlint.config.js`:

```
type(scope): subject

[optional body]

[optional footer]
```

### Types

| Type | Description |
|------|-------------|
| feat | New feature |
| fix | Bug fix |
| docs | Documentation only |
| style | Code style changes (no logic change) |
| refactor | Code refactoring |
| perf | Performance improvement |
| test | Adding/updating tests |
| build | Build system changes |
| ci | CI/CD changes |
| chore | Other changes |
| revert | Revert previous commit |

### Examples

```
feat(auth): add JWT refresh token support
fix(payments): correct M-PESA callback handling
docs(api): update payment endpoint documentation
refactor(members): extract member service to separate module
test(rbac): add permission tests for all endpoints
ci(security): add bandit security scan to pipeline
```

### Commit Message Guidelines

- Subject line: Maximum 100 characters
- Subject line: Minimum 10 characters
- Use present tense ("add" not "added")
- Use imperative mood ("move" not "moves")
- Scope: lowercase, no spaces

## Pull Request Process

### PR Requirements

1. All tests pass
2. Code coverage maintained at 95%+
3. At least one approval from code owner
4. No merge conflicts with target branch
5. PR title follows commit convention

### PR Template

See `.github/PULL_REQUEST_TEMPLATE.md` for the standard PR template.

### Code Review Checklist

- [ ] Code follows coding standards
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] Security considerations addressed
- [ ] Performance impact assessed

## Release Process

### Version Bumping

- **Patch**: Bug fixes, documentation
- **Minor**: New features (backward compatible)
- **Major**: Breaking changes

### Release Steps

1. Create release branch from `develop`
2. Update version in `pyproject.toml` and `package.json`
3. Run full test suite
4. Create PR to `main`
5. After merge, tag release
6. Merge `main` back to `develop`

## Related Documents

- [Coding Standards](CODING_STANDARDS.md)
- [Testing Standards](TESTING_STANDARDS.md)
- [CI/CD Workflows](.github/workflows/)
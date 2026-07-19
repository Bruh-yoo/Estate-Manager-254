# GITHUB CONFIGURATION CHECKLIST

**Document Date**: 2026-07-20  
**Repository**: Estate Manager  
**Status**: Configuration Verification Needed

---

## Overview

This document verifies GitHub repository security and automation settings that cannot be inspected through file inspection alone.

---

## BRANCH PROTECTION

### Main Branch Rules

**Recommended Configuration**:

```
Settings → Branches → Branch protection rules → main
```

- [ ] **Require pull request reviews before merging**
  - Number of approvals required: 2
  - Require review from code owners: YES
  - Dismiss stale pull request approvals: YES
  - Require approval of the latest reviewable push: YES

- [ ] **Require status checks to pass before merging**
  - Require branches to be up to date: YES
  - Required checks:
    - `backend-test` (CI pipeline)
    - `build-and-push` (Docker build)
    - `security` (security scanning)
    - `frontend-test` (frontend tests, when configured)

- [ ] **Require code owners to review**
  - YES (use `.github/CODEOWNERS`)

- [ ] **Allow force pushes**
  - NO (prevent accidental history rewrites)

- [ ] **Allow deletions**
  - NO (prevent accidental branch deletion)

- [ ] **Allow auto-merge**
  - NO (until tests fully automated)

### Implementation

**File**: `.github/settings.yml` (GitHub Apps required)

```yaml
repository:
  name: estate-manager
  
branches:
  - name: main
    protection:
      required_pull_request_reviews:
        required_approving_review_count: 2
        require_code_owner_reviews: true
        dismiss_stale_reviews: true
      required_status_checks:
        strict: true
        contexts:
          - backend-test
          - build-and-push
          - security
      allow_force_pushes: false
      allow_deletions: false
```

---

## CODEOWNERS

**File**: `.github/CODEOWNERS` (Already Present ✅)

**Purpose**: Require specific reviewers for changes to critical files

**Current Setup**:
```
# Root configurations
.github/        @devops-team
docker/         @devops-team
kubernetes/     @devops-team
terraform/      @devops-team

# Backend
backend/        @backend-team
backend/app/api/    @backend-lead

# Frontend
frontend/       @frontend-team
frontend/src/   @frontend-lead

# Database
database/       @dba-team
backend/alembic/    @dba-team

# Security
security/       @security-team
backend/app/core/security.py  @security-lead

# AI
ai/             @ai-team
```

**Action Required**: Update with actual team members

---

## DEPENDABOT

### Purpose
Automatically detect and patch vulnerable dependencies

### Configuration

**File**: `.github/dependabot.yml`

**Create if missing**:
```yaml
version: 2

updates:
  # Python dependencies
  - package-ecosystem: "pip"
    directory: "/backend"
    schedule:
      interval: "weekly"
      day: "monday"
      time: "03:00"
    open-pull-requests-limit: 5
    reviewers:
      - backend-team
    labels:
      - dependencies
      - python
    allow:
      - dependency-type: "all"
    rebase-strategy: "auto"
    commit-message:
      prefix: "chore(deps):"

  # Node dependencies
  - package-ecosystem: "npm"
    directory: "/frontend"
    schedule:
      interval: "weekly"
      day: "monday"
      time: "03:30"
    open-pull-requests-limit: 5
    reviewers:
      - frontend-team
    labels:
      - dependencies
      - javascript
    allow:
      - dependency-type: "all"
    rebase-strategy: "auto"

  # GitHub Actions
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
      day: "monday"
      time: "04:00"
    reviewers:
      - devops-team
    labels:
      - ci-cd

```

**Verification Steps**:
- [ ] Enable Dependabot in repository settings
- [ ] Verify Dependabot tab exists in Pull Requests
- [ ] Check for open security/update PRs
- [ ] Review Dependabot alerts page

---

## CODE SCANNING (Advanced Security)

### GitHub Advanced Security Features

**Repository Settings → Code security and analysis**

#### 1. Code Scanning (SAST)

**Tools**:
- CodeQL (GitHub's static analysis engine)
- Third-party: Snyk, Semgrep

**Configuration File**: `.github/workflows/codeql.yml`

```yaml
name: CodeQL

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]
  schedule:
    - cron: '0 0 * * 0'  # Weekly Sunday

jobs:
  analyze:
    name: Analyze
    runs-on: ubuntu-latest
    
    strategy:
      matrix:
        language: ['python', 'javascript']
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      
      - name: Initialize CodeQL
        uses: github/codeql-action/init@v2
        with:
          languages: ${{ matrix.language }}
      
      - name: Build
        run: |
          if [ "${{ matrix.language }}" = "python" ]; then
            pip install -r backend/requirements.txt
          fi
      
      - name: Perform CodeQL Analysis
        uses: github/codeql-action/analyze@v2
```

**Verification Steps**:
- [ ] Enable CodeQL in repository settings
- [ ] Check "Security" → "Code scanning" alerts
- [ ] Verify alerts appear for new PRs

#### 2. Secret Scanning

**Purpose**: Detect accidentally committed secrets

**Features**:
- Automatic scanning for common patterns (API keys, tokens, passwords)
- Custom patterns for organization-specific secrets
- Alert notifications
- Push protection (optional)

**Configuration**:
```yaml
# .github/secret_scanning_patterns.yml
patterns:
  - name: AWS Access Key
    pattern: AKIA[0-9A-Z]{16}
  - name: QuickBooks Realm ID
    pattern: QB_REALM_ID=[0-9]{10,}
```

**Verification Steps**:
- [ ] Enable Secret Scanning in repository settings
- [ ] Check "Security" → "Secret scanning" alerts
- [ ] Enable push protection (prevent commits with secrets)
- [ ] Review any historical findings

#### 3. Dependency Scanning

**Purpose**: Identify vulnerable dependencies

**Tools**:
- GitHub's Dependency scanning
- Dependabot (covered above)

**Verification Steps**:
- [ ] Check "Security" → "Dependabot alerts"
- [ ] Review critical vulnerabilities
- [ ] Verify Dependabot PRs are created

---

## SECURITY SETTINGS

### General Security

**Settings → Security**

- [ ] **Enable two-factor authentication (2FA)** for all team members
- [ ] **Require signed commits** for main branch
- [ ] **Enable SAML SSO** (if enterprise)
- [ ] **Enable Security advisories** (GitHub Advisory Database)

### Collaboration

**Settings → Manage access**

- [ ] Verify team members have appropriate roles
- [ ] Remove inactive collaborators
- [ ] Document team structure in `.github/CODEOWNERS`

### Data & Privacy

**Settings → Data & privacy**

- [ ] **GitHub Actions**: Restrict to approved actions
- [ ] **Default permissions**: Set to "Read repository contents only"
- [ ] **Workflows**: Require approval from maintainers

---

## ACTIONS CONFIGURATION

### Workflow Approval

**Settings → Actions → General**

- [ ] **Workflow permissions**
  - Set to: "Read repository contents only"
  - Allow creation of PR?: NO

- [ ] **Required approval**
  - First-time contributors: APPROVE
  - Public forks: DO NOT APPROVE

### Artifact Retention

- [ ] Set to: 30 days (default)
- [ ] Cleanup old artifacts automatically

---

## LABELS

**Settings → Labels**

**Recommended Labels**:
```
bug           - Bug report / defect (red)
feature       - New feature request (blue)
documentation - Documentation improvement (cyan)
enhancement   - Enhancement to existing feature (lightblue)
refactor      - Code refactoring (purple)
test          - Test-related changes (orange)
security      - Security-related changes (dark red)
performance   - Performance improvement (green)
dependencies  - Dependency updates (gray)
ci            - CI/CD changes (yellow)
deferred      - Deferred to future phase (light gray)
blocked       - Blocked on external issue (black)
good-first-issue  - Good for first-time contributors (lightgreen)
help-wanted   - Help wanted (green)
question      - Question / discussion (blue)
```

---

## MILESTONES

**Issues & Pull Requests → Milestones**

**Recommended Milestones**:
```
Phase 1 - Foundation (Due: 2026-08-01)
  ├── Core Backend
  ├── Frontend
  ├── Database
  └── Infrastructure

Phase 2 - AI & Integrations (Due: 2026-08-31)
  ├── AI Platform
  ├── Excel Import
  ├── QuickBooks
  └── Advanced Integrations

Phase 3 - Mobile & Advanced (Due: 2026-09-30)
  ├── Mobile App
  ├── Advanced Features
  └── Multi-region

Release 1.0 (Due: 2026-09-30)
```

---

## ISSUES & PULL REQUESTS

### Templates

**Files**: Already Present ✅
- `.github/PULL_REQUEST_TEMPLATE.md`
- `.github/ISSUE_TEMPLATE/bug_report.md`
- `.github/ISSUE_TEMPLATE/feature_request.md`

**Action**: Review and update if needed

### Automation

**Settings → Code and automation**

- [ ] **Auto-link references**: Enable
- [ ] **Auto-merge**: Allow only when all checks pass
- [ ] **Dismiss stale PR reviews**: Enable

---

## CI/CD COVERAGE REPORTING

### Current Setup

**Workflows** (Already Present ✅):
- `.github/workflows/ci.yml` - Backend tests, coverage collection
- `.github/workflows/cd.yml` - Deployment
- `.github/workflows/security.yml` - Security scanning

### Coverage Gate Integration

**Update `.github/workflows/ci.yml`**:
```yaml
- name: Check Coverage
  run: |
    cd backend
    coverage report --fail-under=85
```

### Coverage Badge

**Add to README.md**:
```markdown
[![Coverage](https://img.shields.io/codecov/c/github/your-org/estate-manager)](https://codecov.io/gh/your-org/estate-manager)
```

**Enable Codecov Integration**:
1. Sign up at codecov.io
2. Connect GitHub repository
3. Add token to GitHub secrets (if needed)
4. Coverage will be reported automatically

---

## SETUP CHECKLIST

### Phase 1 (Immediate)
- [ ] Configure branch protection on main
- [ ] Update .github/CODEOWNERS with team members
- [ ] Enable Dependabot
- [ ] Enable CodeQL scanning
- [ ] Enable Secret scanning
- [ ] Configure GitHub Actions permissions

### Phase 2 (Before Phase 2 starts)
- [ ] Configure custom secret patterns
- [ ] Set up Codecov integration
- [ ] Configure advanced security alerts
- [ ] Set up automated labeling
- [ ] Create milestones

### Phase 3 (Ongoing)
- [ ] Review and update security settings quarterly
- [ ] Audit repository access
- [ ] Review security alerts
- [ ] Update CODEOWNERS as team grows

---

## RESOURCES

- [GitHub Docs: About branch protection rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
- [GitHub Docs: Dependabot](https://docs.github.com/en/code-security/dependabot)
- [GitHub Docs: Code scanning](https://docs.github.com/en/code-security/code-scanning)
- [GitHub Docs: Secret scanning](https://docs.github.com/en/code-security/secret-scanning)

---

**Document Created**: 2026-07-20  
**Authority**: DevOps Lead, Security Team  
**Review Cycle**: Quarterly

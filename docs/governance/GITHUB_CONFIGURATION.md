# GitHub Repository Governance Configuration

**Status**: Configuration guide for branch protection, CI enforcement, and security settings  
**Updated**: 2026-07-20

## Branch Protection Rules (main branch)

### Required Configuration in GitHub UI

**Path**: Settings → Branches → Branch protection rules

#### 1. Require Pull Request Reviews
- [x] Require a pull request before merging: **YES**
- [x] Require reviews from code owners: **YES**
- [x] Number of required review approvals: **2**
- [x] Dismiss stale pull request approvals when new commits are pushed: **YES**
- [x] Require approval of the latest reviewable push: **YES**

#### 2. Require Status Checks to Pass Before Merging
- [x] Require branches to be up to date before merging: **YES**
- [x] Required status checks (must be passing):
  - `backend-test` (from ci.yml)
  - `frontend-test` (from ci.yml)
  - `build-and-push` (from ci.yml)
  - `security-scan` (from security.yml)

#### 3. Additional Protection Rules
- [x] Require code owner approval: **YES** (see .github/CODEOWNERS)
- [x] Allow force pushes: **NO**
- [x] Allow deletions: **NO**
- [x] Allow auto-merge: **NO** (until full automation verified)

#### 4. Restrict Who Can Push to Matching Branches
- [x] Restrict who can push to matching branches: **YES (admin only)**

---

## CI/CD Pipeline Configuration

### Continuous Integration Workflow (.github/workflows/ci.yml)

**Status**: ✅ Active

- Backend tests with Postgres service container
- Frontend linting and tests
- Code coverage reporting to Codecov
- Docker image build and push to GitHub Container Registry

**Coverage Reporting**:
- Backend: `pytest --cov=app --cov-report=xml --cov-report=term-missing`
- Fails CI if coverage drops below configured threshold
- Reports uploaded to Codecov

### Security Scanning (.github/workflows/security.yml)

**Status**: ✅ Active

- pip-audit for Python dependency vulnerabilities
- bandit for Python code security issues
- npm audit for JavaScript dependencies
- TruffleHog for secret detection

### Dependency Management (.github/dependabot.yml)

**Status**: ✅ Active

- Python (backend): Weekly updates, 5 max open PRs
- JavaScript (frontend): Weekly updates, 5 max open PRs
- GitHub Actions: Weekly updates
- All configured with auto-rebase

**Enable in GitHub UI**: Settings → Code and automation → Dependabot

---

## CODEOWNERS Configuration

**File**: .github/CODEOWNERS

**Purpose**: Automatically request reviews from code owners for PRs affecting their areas

**Current Configuration**:
```
# Root infrastructure
.github/          @devops-team
docker/           @devops-team
kubernetes/       @devops-team
terraform/        @devops-team

# Backend
backend/          @backend-team
backend/app/api/  @backend-lead
backend/app/core/ @security-lead

# Frontend
frontend/         @frontend-team

# Database
database/         @dba-team
backend/alembic/  @dba-team

# Security
security/         @security-team

# AI
ai/               @ai-team
```

**Action Required**: Replace team names with actual GitHub user handles or team slugs

---

## Required GitHub Settings

### Code Security and Analysis

**Path**: Settings → Code security and analysis

- [x] Dependabot alerts: **ENABLE**
- [x] Dependabot security updates: **ENABLE**
- [x] Dependency graph: **ENABLE**
- [x] Secret scanning: **ENABLE** (if using GitHub Advanced Security)
- [x] Push protection: **ENABLE** (if using GitHub Advanced Security)

### Secrets Management

**Action Required**: Add to Settings → Secrets and Variables → Actions

```
GITHUB_TOKEN - (auto-provided by GitHub)
SSH_KEY - (for deployment, if using SSH)
REGISTRY_USERNAME - (container registry username)
REGISTRY_PASSWORD - (container registry password)
CODECOV_TOKEN - (for coverage reporting)
```

---

## Actions Permissions

**Path**: Settings → Actions → General

- [x] Actions permissions: **Allow all actions and reusable workflows**
- [x] Default permissions: **Read repository contents only**
- [x] Workflow permissions:
  - Read/write permissions: **CHECKED** (for CI deployments)
  - Allow GitHub Actions to create pull requests: **CHECKED**

---

## Labels

**Path**: Settings → Labels

**Recommended Labels**:
- `bug` - Bug reports
- `enhancement` - Enhancement requests
- `documentation` - Documentation updates
- `dependencies` - Dependency updates
- `python` - Python-related issues
- `javascript` - JavaScript-related issues
- `ci-cd` - CI/CD pipeline changes
- `security` - Security-related changes
- `critical` - Critical blockers
- `blocked` - Blocked by external issue
- `deferred` - Deferred to future phase

---

## Milestones

**Path**: Issues & Pull Requests → Milestones

**Active Milestones**:
- Phase 1 - Foundation (Due: 2026-08-01)
- Phase 2 - AI & Integrations (Due: 2026-08-31)
- Release 1.0 (Due: 2026-09-30)

---

## Protected Branches

**Main Branch** (`main`):
- Production branch
- Requires all checks listed above
- No force push
- No deletion

**Develop Branch** (`develop`):
- Development branch
- Requires 1 review
- Allows force push
- Can be deleted (for cleanup)

---

## Automated Workflows Status

| Workflow | File | Status | Trigger |
|----------|------|--------|---------|
| CI/CD Pipeline | ci.yml | ✅ Active | Push to main/develop, PR |
| Security Scan | security.yml | ✅ Active | Push to main/develop, PR, weekly |
| Dependabot | dependabot.yml | ✅ Configured | Weekly, auto-rebase |

---

## Verification Checklist

- [ ] Branch protection rules configured for main
- [ ] 2 required reviewers configured
- [ ] All CI status checks required
- [ ] CODEOWNERS file with actual team members
- [ ] Dependabot enabled and configured
- [ ] Security scanning enabled
- [ ] Secrets configured in GitHub
- [ ] Codecov integration active (if using)
- [ ] Labels created
- [ ] Milestones configured
- [ ] Protected branches set up

---

## Next Steps

1. **Configure Branch Protection** (requires admin access)
   - Go to Settings → Branches
   - Create rule for main branch
   - Enable all protections listed above

2. **Enable Dependabot** (requires Advanced Security or free GitHub)
   - Go to Settings → Code security and analysis
   - Enable Dependabot alerts and security updates

3. **Update CODEOWNERS**
   - Edit .github/CODEOWNERS
   - Replace team slugs with actual GitHub user handles

4. **Verify Workflows**
   - Go to Actions tab
   - Confirm all workflows show green status

5. **Test CI Enforcement**
   - Create test PR to verify branch protection
   - Confirm all checks run and block merge until passing

---

**Document Version**: 1.0  
**Last Updated**: 2026-07-20  
**Authority**: DevOps Lead, Security Team

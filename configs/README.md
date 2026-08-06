# Configs Directory

## Release Notes (2026-08-04)

### Verified Repository Baseline
- The configuration workspace is present as the repo’s environment and deployment configuration surface
- The active runtime proof remains the frontend dev server at `http://localhost:4028` and the FastAPI backend auth path under PostgreSQL
- Documentation follows the same verified-state framing as the rest of the monorepo rather than describing the configs area as a generic future scaffold

Application configuration files and templates.

## Subdirectories

### `/templates`
- Docker compose templates
- Kubernetes templates
- Configuration templates

### `/env`
- Environment configuration templates
- Example .env files for different scenarios

### `/secrets`
- Secret management examples
- Vault configuration
- Secret templates (never commit actual secrets)

## Configuration Files

### Environment Variables
- `.env.example` - Example environment variables (root)
- `.env.development` - Development environment (root)

### Docker
- `docker-compose.yml` - Local development stack (root)
- `Dockerfile` - Backend and frontend images (backend/, frontend/)

### Kubernetes
- Deployment manifests
- Service definitions
- ConfigMaps
- Secrets templates

### Terraform
- Infrastructure modules
- Provider configurations
- Variable definitions

## Usage

```bash
# Development
cp .env.example .env.development
docker-compose up

# Production
export $(cat .env.production | xargs)
kubectl apply -f kubernetes/
```

## Note

All sensitive configuration should use environment variables or Kubernetes secrets. Never commit:
- `.env.production`
- API keys or credentials
- Terraform state files
- Private keys

See `.gitignore` for complete list of ignored files.

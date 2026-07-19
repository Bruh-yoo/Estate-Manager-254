# Configs Directory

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

### Kubernetes (Phase 2)
- Deployment manifests
- Service definitions
- ConfigMaps
- Secrets templates

### Terraform (Phase 2)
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

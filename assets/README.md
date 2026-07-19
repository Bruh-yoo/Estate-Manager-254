# Assets Directory

This directory contains static assets used by the Estate Manager platform.

## Subdirectories

### `/images`
- Logo files
- Icons (SVG, PNG)
- UI graphics
- Documentation images

### `/fonts`
- Custom fonts
- Web font files

### `/documents`
- Sample documents
- Templates
- Agreement templates

### `/data`
- Sample/seed data
- Fixtures for testing
- Migration data

## .gitignore

Sensitive assets should not be committed. Use environment variables for:
- API keys
- Credentials
- Secrets

## Usage

```typescript
import logo from '@/assets/images/logo.svg';
import { customFont } from '@/assets/fonts/custom.ttf';
```

## Note

Most assets will be served from:
1. `/public` directory (Next.js static files)
2. MinIO/S3 (production static hosting)
3. CDN (CloudFront/Cloudflare)

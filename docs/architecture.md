# Architecture Documentation

## Release Notes (2026-08-04)

### Verified Runtime Baseline
- **Frontend**: Next.js dev server running locally on `http://localhost:4028`
- **Backend**: FastAPI import path verified with the expected local environment settings
- **Auth DB path**: PostgreSQL-backed auth regression suite verified with `5 passed, 48 warnings in 21.35s`

### Current Architecture Status
- **Web Application**: Implemented in the active frontend workspace
- **API Application**: Implemented in the backend FastAPI workspace
- **Mobile Application**: Scaffolded as a mobile workspace with Expo-oriented structure
- **AI Services**: Present in the repo as integrated service and agent modules

## Overview

Estate Manager follows a modern microservices-inspired architecture with a monorepo structure. This document provides a comprehensive overview of the system architecture.

## C4 Model

### Context Diagram

The system context diagram shows Estate Manager at the center, integrating with external systems:

- **M-PESA Daraja API** - Payment processing for Kenyan mobile money
- **QuickBooks API** - Financial accounting integration
- **Twilio SMS** - SMS notifications
- **SMTP/Email** - Email communications
- **WhatsApp Business** - WhatsApp messaging

### Container Diagram

The application is organized into the following containers:

- **Web Application** (Next.js 15) - Member, Admin, and Board portals *(Planned - Phase 4)*
- **Mobile Application** (React Native) - Mobile app for members *(Planned - Phase 5)*
- **API Application** (FastAPI) - Core REST API *(Implemented - Backend/)*
- **AI Services** (Python) - AI agents and RAG system *(Planned - AI/)*
- **PostgreSQL 15** - Primary database *(Implemented - Database/)*
- **Redis 7** - Cache and message queue *(Implemented - docker-compose.yml)*
- **Object Storage** (MinIO/S3) - Document storage *(Implemented - docker-compose.yml)*

### C4 Container Implementation Status

| Container | Status | Notes |
|-----------|--------|-------|
| Web Application (Next.js) | Planned | Phase 4 - Frontend placeholder exists |
| Mobile Application (React Native) | Planned | Phase 5 - Mobile placeholder exists |
| API Application (FastAPI) | Implemented | Backend/ with full implementation |
| AI Services (Python) | Planned | AI/ placeholder exists |
| PostgreSQL | Implemented | Database/ with init scripts |
| Redis | Implemented | CacheService in backend/app/core/cache.py, configured in docker-compose.yml |
| Object Storage (MinIO/S3) | Implemented | MinIO configuration in config.py, service in docker-compose.yml |

### Component Diagram

The backend API consists of the following components:

- **Auth Module** - Authentication and authorization
- **Members Module** - Member profile management
- **Properties Module** - Property and plot management
- **Contributions Module** - Contribution tracking
- **Payments Module** - Payment processing
- **Security Module** - Security operations
- **Governance Module** - Board and meeting management
- **Maintenance Module** - Maintenance requests
- **Communications Module** - SMS, email, WhatsApp
- **AI Module** - AI-powered features

## Design Patterns

### Repository Pattern

Abstracts data access logic, providing a clean interface for database operations.

### Service Layer Pattern

Encapsulates business logic in service classes, keeping endpoints thin and focused.

### Factory Pattern

Used for creating payment processors and notification handlers based on type.

### Strategy Pattern

Implements flexible algorithms for penalty calculation, report generation, and data processing.

### Observer Pattern

Enables event-driven notifications through multiple channels (email, SMS, push).

## Cross-Cutting Concerns

### Logging

Structured logging using `structlog` with JSON output in production and console output in development.

### Error Handling

Centralized error handling with consistent API response format.

### Caching

Redis-based caching for frequently accessed data and session management.

### Rate Limiting

API rate limiting using `slowapi` to prevent abuse.

### Security

- JWT-based authentication
- Role-based access control (RBAC)
- Security headers (CSP, HSTS, X-Frame-Options)
- Password hashing with bcrypt

## Scalability

- Stateless services for horizontal scaling
- Database connection pooling
- Redis for session sharing
- CDN for static assets
- Read replicas for reporting

## Technology Stack

- **Frontend**: Next.js 16, React 19, TypeScript, Tailwind CSS
- **Backend**: FastAPI, Python 3.11+, SQLAlchemy, PostgreSQL
- **Mobile**: React Native, Expo
- **Infrastructure**: Docker, Docker Compose, Kubernetes
- **CI/CD**: GitHub Actions, GitHub Container Registry

## Related Documentation

- [Phase 1 Architecture Details](./architecture/PHASE_1_ARCHITECTURE.md)
- [Phase 2 Database Design](./architecture/PHASE_2_DATABASE.md)
- [Phase 4 Backend Foundation](./architecture/PHASE_4_BACKEND.md)
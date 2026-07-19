---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/requirements/PHASE_0_FOUNDATION.md"
  - "docs/standards/API_STANDARDS.md"
---

# Glossary

## Overview

This document defines key terms and acronyms used in the Estate Manager project.

## Technical Terms

| Term | Definition |
|------|------------|
| API | Application Programming Interface - REST endpoints for system interaction |
| JWT | JSON Web Token - Standard for securely transmitting information |
| RBAC | Role-Based Access Control - Permission model based on user roles |
| ORM | Object-Relational Mapping - Database abstraction layer |
| CI/CD | Continuous Integration/Continuous Deployment - Automated build and deployment |
| PWA | Progressive Web App - Web application with mobile-like features |
| CDN | Content Delivery Network - Distributed cache for static assets |
| SLA | Service Level Agreement - Uptime and performance guarantees |

## Estate Management Terms

| Term | Definition |
|------|------------|
| Estate | Gated residential community managed by the platform |
| Member | Registered resident of an estate with system access |
| Tenant | Non-owner resident of an estate property |
| Property | Plot or unit within an estate |
| Contribution | Regular payment from members for estate upkeep |
| Service Charge | Monthly fee for estate services |
| Penalty | Late fee for overdue payments |
| Carry-forward | Unpaid balance moved to next billing period |

## Security Terms

| Term | Definition |
|------|------------|
| MFA | Multi-Factor Authentication - Additional security layer |
| TOTP | Time-based One-Time Password - Standard for 2FA |
| PII | Personally Identifiable Information - Sensitive user data |
| CSP | Content Security Policy - Browser security feature |
| HSTS | HTTP Strict Transport Security - HTTPS enforcement |
| XSS | Cross-Site Scripting - Injection attack type |
| CSRF | Cross-Site Request Forgery - Authentication attack type |
| OWASP | Open Web Application Security Project - Security standards |

## Payment Terms

| Term | Definition |
|------|------------|
| M-PESA | Safaricom mobile money service |
| STK Push | M-PESA SIM Toolkit push payment |
| B2C | Business to Customer payment |
| B2B | Business to Business payment |
| Till | M-PESA payment collection account |
| PayBill | M-PESA business payment number |

## AI Terms

| Term | Definition |
|------|------------|
| LLM | Large Language Model - AI for text generation |
| GPT | Generative Pre-trained Transformer - OpenAI model family |
| RAG | Retrieval-Augmented Generation - AI with context |
| Prompt | Input to AI model |
| Token | Unit of text for AI processing |
| Embedding | Vector representation of text |
| Vector DB | Database for vector embeddings |

## Compliance Terms

| Term | Definition |
|------|------------|
| DPA | Data Protection Act (Kenya 2019) |
| GDPR | General Data Protection Regulation (EU) |
| PII | Personally Identifiable Information |
| DPIA | Data Protection Impact Assessment |
| DPI | Data Protection Officer |
| Consent | User agreement for data processing |
| Right to Erasure | User right to delete their data |

## Infrastructure Terms

| Term | Definition |
|------|------------|
| Docker | Containerization platform |
| Kubernetes | Container orchestration system |
| Terraform | Infrastructure as Code tool |
| Helm | Kubernetes package manager |
| Ingress | HTTP routing layer in Kubernetes |
| ConfigMap | Configuration storage in Kubernetes |
| Secret | Sensitive data storage in Kubernetes |

## Development Terms

| Term | Definition |
|------|------------|
| Monorepo | Single repository for multiple projects |
| Fastify | Node.js web framework (not used, for reference) |
| Pydantic | Python data validation library |
| SQLAlchemy | Python ORM library |
| Alembic | Database migration tool |
| Factory Boy | Test data generation library |
| Structlog | Structured logging library |

## Related Documents

- [Project Charter](PROJECT_CHARTER.md)
- [API Standards](docs/standards/API_STANDARDS.md)
- [Security Standards](docs/standards/SECURITY_STANDARDS.md)
---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/architecture/PHASE_1_ARCHITECTURE.md"
---

# Additional Architecture Diagrams

## Legend

| Status | Description |
|--------|-------------|
| **IMPLEMENTED** | Container is in active development with real code |
| **PLANNED** | Container is scaffolded for future implementation |
| **STUB** | Container exists as placeholder only |

## Deployment Diagram

The deployment diagram shows the physical deployment of the system:

```mermaid
graph TB
    subgraph "Production Environment"
        subgraph "Kubernetes Cluster"
            subgraph "Frontend Namespace"
                Web[Web Application<br/>Next.js<br/><i>PLANNED</i>]
            end
            subgraph "Backend Namespace"
                API[API Application<br/>FastAPI<br/><i>IMPLEMENTED</i>]
                AI[AI Services<br/>Python<br/><i>PLANNED</i>]
            end
            subgraph "Data Namespace"
                DB[(PostgreSQL<br/><i>IMPLEMENTED</i>)]
                Cache[(Redis<br/><i>IMPLEMENTED</i>)]
                Storage[(MinIO/S3<br/><i>IMPLEMENTED</i>)]
            end
        end
        subgraph "External Services"
            M-Pesa[M-PESA API]
            Twilio[Twilio API]
            OpenAI[OpenAI API]
            QuickBooks[QuickBooks API]
        end
    end

    Web -.->|HTTPS| API
    API -->|SQL| DB
    API -->|Cache| Cache
    API -->|Files| Storage
    API -->|API| M-Pesa
    API -->|API| Twilio
    AI -.->|SQL| DB
    AI -.->|Cache| Cache
    AI -.->|API| OpenAI
    AI -.->|API| QuickBooks
```

**Note**: Web Application and AI Services are planned (Phase 4/7). Currently only Backend and Data namespaces are implemented.

## Infrastructure Diagram

The infrastructure diagram shows the cloud infrastructure:

```mermaid
graph TB
    subgraph "AWS Cloud"
        subgraph "VPC"
            subgraph "Public Subnet"
                ALB[Application Load Balancer]
                WAF[WAF]
            end
            subgraph "Private Subnet"
                subgraph "EKS Cluster"
                    K8s[K8s Control Plane]
                end
                subgraph "RDS"
                    RDS[(PostgreSQL RDS)]
                end
                subgraph "ElastiCache"
                    EC[(Redis)]
                end
                subgraph "S3"
                    S3[(Object Storage)]
                end
            end
        end
        subgraph "Route 53"
            DNS[DNS]
        end
    end

    Users -->|HTTPS| DNS
    DNS --> ALB
    ALB --> WAF
    WAF --> K8s
    K8s --> RDS
    K8s --> EC
    K8s --> S3
```

**Note**: Infrastructure is planned (Phase 21). Currently using Docker Compose for local development.

## Network Diagram

The network diagram shows the network flow:

```mermaid
flowchart LR
    subgraph "Internet"
        Users[Users]
    end

    subgraph "Edge"
        CDN[CDN]
        WAF[WAF]
    end

    subgraph "Platform"
        API[API Gateway]
        Auth[Auth Service]
        Services[Backend Services]
    end

    subgraph "Data"
        DB[(Database)]
        Cache[(Cache)]
    end

    Users -->|HTTPS| CDN
    CDN -->|HTTPS| WAF
    WAF -->|HTTPS| API
    API -->|Internal| Auth
    API -->|Internal| Services
    Services -->|SQL| DB
    Services -->|Redis| Cache
```

## Data-Flow Diagram

The data-flow diagram shows how data moves through the system:

```mermaid
flowchart LR
    subgraph "Input"
        User[User Input]
        M-Pesa[M-PESA Callback]
        Email[Email]
    end

    subgraph "Processing"
        API[API Layer]
        Service[Service Layer]
        AI[AI Processing]
    end

    subgraph "Storage"
        DB[(Database)]
        Cache[(Cache)]
        Files[(File Storage)]
    end

    subgraph "Output"
        Web[Web UI]
        Mobile[Mobile UI]
        Report[Reports]
    end

    User -->|API Request| API
    M-Pesa -->|Webhook| API
    Email -->|SMTP| API

    API --> Service
    Service -->|Read/Write| DB
    Service -->|Cache| Cache
    Service -->|Files| Files

    AI -->|Analyze| DB
    AI -->|Cache| Cache

    Service -->|Response| Web
    Service -->|Response| Mobile
    AI -->|Generate| Report
```

## Sequence Diagram - Login

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant Database
    participant Cache

    User->>Frontend: Enter credentials
    Frontend->>API: POST /auth/login
    API->>Database: SELECT user WHERE email
    Database-->>API: User record
    API->>API: Verify password
    API->>API: Generate JWT + Refresh Token
    API->>Cache: Store refresh token
    API-->>Frontend: Return tokens
    Frontend-->>User: Store tokens, redirect
```

## Sequence Diagram - Payment Creation

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant Database
    participant M-Pesa

    User->>Frontend: Create payment
    Frontend->>API: POST /api/payments
    API->>Database: INSERT payment record
    Database-->>API: Payment ID
    API->>M-Pesa: STK Push request
    M-Pesa-->>API: Request accepted
    API-->>Frontend: Return payment status
    Frontend-->>User: Show confirmation

    M-Pesa->>API: Callback (payment result)
    API->>Database: UPDATE payment status
    API->>Database: INSERT notification
```

## Domain Model

```mermaid
classDiagram
    class User {
        +int id
        +string email
        +string password_hash
        +string role
        +datetime created_at
    }

    class Member {
        +int id
        +int user_id
        +string member_number
        +string phone
        +string status
    }

    class Property {
        +int id
        +string plot_number
        +string type
        +int member_id
    }

    class Contribution {
        +int id
        +int property_id
        +decimal amount
        +date due_date
        +string status
    }

    class Payment {
        +int id
        +int contribution_id
        +decimal amount
        +string method
        +string status
        +string reference
    }

    class SecurityIncident {
        +int id
        +string type
        +string description
        +datetime timestamp
        +string status
    }

    User "1" --> "1" Member : has
    Member "1" --> "*" Property : owns
    Property "1" --> "*" Contribution : has
    Contribution "1" --> "*" Payment : generates
    Member "1" --> "*" SecurityIncident : reports
```

## Business Capability Map

```mermaid
mindmap
  root((Estate Manager))
    Members
      Registration
      Profile Management
      Property Assignment
    Finance
      Contributions
      Payments
      Penalties
      Reports
    Security
      CCTV
      Incidents
      Visitors
      Gate Control
    Governance
      Meetings
      Resolutions
      Voting
    Maintenance
      Work Orders
      Vendors
      Assets
    Communications
      Email
      SMS
      WhatsApp
      Push
    AI
      Analytics
      Predictions
      Recommendations
```

## C4 Container Implementation Status

| Container | Status | Notes |
|-----------|--------|-------|
| Web Application (Next.js) | Planned | Phase 4 - Frontend placeholder exists |
| Mobile Application (React Native) | Planned | Phase 5 - Mobile placeholder exists |
| API Application (FastAPI) | Implemented | Backend/ with full implementation |
| AI Services (Python) | Planned | AI/ placeholder exists |
| PostgreSQL | Implemented | Database/ with init scripts |
| Redis | Implemented | CacheService in backend/app/core/cache.py, configured in docker-compose.yml |
| Object Storage (MinIO/S3) | Implemented | MinIO configuration in config.py, service in docker-compose.yml |

## Related Documents

- [Phase 1 Architecture](PHASE_1_ARCHITECTURE.md)
- [Technology Stack](docs/TECHNOLOGY_STACK.md)
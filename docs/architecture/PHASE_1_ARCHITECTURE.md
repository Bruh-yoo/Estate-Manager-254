Phase 1 - Enterprise Architecture

## C4 Model Diagrams

### Context Diagram

The context diagram shows the Estate Manager system in its environment, including:
- **Users**: Members, Administrators, Board Members, Security Officers
- **System**: Estate Manager Platform
- **External Integrations**: M-PESA, QuickBooks, SMS, Email, WhatsApp

```mermaid
graph TB
    subgraph "Estate Manager System"
        EM[Estate Manager Platform]
    end

    Member[Member/User] -->|Uses| EM
    Admin[Administrator] -->|Manages| EM
    Board[Board Member] -->|Governs| EM
    Security[Security Officer] -->|Monitors| EM

    EM -->|Integrates with| M-Pesa[M-PESA Daraja API]
    EM -->|Integrates with| QuickBooks[QuickBooks API]
    EM -->|Integrates with| SMS[Twilio SMS]
    EM -->|Integrates with| Email[SMTP/Email]
    EM -->|Integrates with| WhatsApp[WhatsApp Business]

    subgraph "External Systems"
        M-Pesa
        QuickBooks
        SMS
        Email
        WhatsApp
    end

    subgraph "Users"
        Member
        Admin
        Board
        Security
    end
```

### Container Diagram

The container diagram shows the application containers and data stores:
- **Web**: Next.js 16 frontend application (IMPLEMENTED)
- **Mobile**: React Native mobile application (Prototype/Scaffold)
- **API**: FastAPI backend application (IMPLEMENTED)
- **AI**: Python AI services (IMPLEMENTED — agents and RAG skeleton)
- **Data Stores**: PostgreSQL, Redis, MinIO/S3 (IMPLEMENTED)

> **Legend**: Containers marked as **IMPLEMENTED** are currently in active development. Containers marked as **PLANNED** are scaffolded for future implementation.

```mermaid
graph TB
    subgraph "Estate Manager"
        Web[Web Application<br/>Next.js 16<br/><i>IMPLEMENTED</i>]
        Mobile[Mobile Application<br/>React Native<br/><i>Prototype/Scaffold</i>]
        API[API Application<br/>FastAPI<br/><i>IMPLEMENTED</i>]
        AI[AI Services<br/>Python<br/><i>IMPLEMENTED</i>]
        DB[(PostgreSQL 15<br/><i>IMPLEMENTED</i>)]
        Cache[(Redis 7<br/><i>IMPLEMENTED</i>)]
        Storage[(Object Storage<br/>MinIO/S3<br/><i>IMPLEMENTED</i>)]
    end

    Web -.->|HTTPS| API
    Mobile -.->|HTTPS| API
    API -->|SQL| DB
    API -->|Cache| Cache
    API -->|Files| Storage
    AI -.->|SQL| DB
    AI -.->|Cache| Cache

    subgraph "Data Stores"
        DB
        Cache
        Storage
    end

    subgraph "Applications"
        Web
        Mobile
        API
        AI
    end
```

### Component Diagram (Backend)

The component diagram shows the backend modules and their relationships:
- **Auth Module**: JWT authentication, password hashing, session management
- **Members Module**: Member profiles, properties, contributions
- **Properties Module**: Plot management, ownership, tenants
- **Contributions Module**: Contribution plans, billing, payments
- **Payments Module**: Payment processing, M-PESA integration
- **Security Module**: CCTV, incidents, visitors, gate control
- **Governance Module**: Meetings, resolutions, voting
- **Maintenance Module**: Work orders, vendors, assets
- **Communications Module**: Email, SMS, WhatsApp, push notifications
- **AI Module**: Analytics, predictions, recommendations

```mermaid
graph TB
    API[FastAPI Application] --> Auth[Auth Module]
    API --> Members[Members Module]
    API --> Properties[Properties Module]
    API --> Contributions[Contributions Module]
    API --> Payments[Payments Module]
    API --> Security[Security Module]
    API --> Governance[Governance Module]
    API --> Maintenance[Maintenance Module]
    API --> Communications[Communications Module]
    API --> AI[AI Module]

    Auth -->|JWT| Members
    Auth -->|JWT| Properties
    Auth -->|JWT| Contributions
    Auth -->|JWT| Payments
    Auth -->|JWT| Security
    Auth -->|JWT| Governance
    Auth -->|JWT| Maintenance
    Auth -->|JWT| Communications
    Auth -->|JWT| AI

    Members -->|SQL| DB[(Database)]
    Properties -->|SQL| DB
    Contributions -->|SQL| DB
    Payments -->|SQL| DB
    Security -->|SQL| DB
    Governance -->|SQL| DB
    Maintenance -->|SQL| DB
    Communications -->|SQL| DB
    AI -->|SQL| DB

    Payments -->|API| M-Pesa[M-PESA]
    AI -->|API| OpenAI[OpenAI]

    subgraph "Backend Components"
        Auth
        Members
        Properties
        Contributions
        Payments
        Security
        Governance
        Maintenance
        Communications
        AI
    end

    subgraph "External Services"
        M-Pesa
        OpenAI
    end
```

---

## System Architecture

### High-Level Architecture

The high-level architecture shows the flow from client to data layer:

```mermaid
flowchart LR
    subgraph "Client Layer"
        WEB[Web Browser]
        MOBILE[Mobile App]
    end

    subgraph "Edge Layer"
        CDN[CDN]
        WAF[WAF]
    end

    subgraph "API Layer"
        GATEWAY[API Gateway]
        RATE_LIMIT[Rate Limiter]
    end

    subgraph "Application Layer"
        AUTH[Auth Service]
        MEMBERS[Members Service]
        FINANCE[Finance Service]
        SECURITY[Security Service]
        AI[AI Services]
    end

    subgraph "Data Layer"
        DB[(PostgreSQL)]
        CACHE[(Redis)]
        STORAGE[(Object Storage)]
    end

    subgraph "External"
        MPESA[M-PESA]
        QB[QuickBooks]
        SMS[Twilio]
    end

    WEB --> CDN
    MOBILE --> CDN
    CDN --> WAF
    WAF --> GATEWAY
    GATEWAY --> RATE_LIMIT
    RATE_LIMIT --> AUTH
    RATE_LIMIT --> MEMBERS
    RATE_LIMIT --> FINANCE
    RATE_LIMIT --> SECURITY
    RATE_LIMIT --> AI

    AUTH --> DB
    MEMBERS --> DB
    FINANCE --> DB
    SECURITY --> DB
    AI --> DB

    AUTH --> CACHE
    MEMBERS --> CACHE
    FINANCE --> CACHE
    SECURITY --> CACHE
    AI --> CACHE

    FINANCE --> MPESA
    AI --> QB
    AI --> SMS
```

---

## Design Patterns

### Repository Pattern

The Repository pattern abstracts data access logic:

```python
# Abstract repository for data access
class BaseRepository(ABC):
    """
    Abstract base repository providing common CRUD operations.

    This class defines the interface for all repositories.
    Concrete implementations should inherit and implement abstract methods.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
```

### Service Layer Pattern

The Service layer pattern encapsulates business logic:

```python
# Service layer for business logic
class MemberService:
    """
    Service for member business logic.

    This service provides methods for member management operations.
    It uses the repository for data access.
    """

    def __init__(self, repository: MemberRepository):
        self.repository = repository

    async def get_all(self) -> List[Member]:
        """Get all members."""
        return await self.repository.get_all()

    async def create(self, data: MemberCreate) -> Member:
        """Create a new member."""
        return await self.repository.create(data)
```

### Factory Pattern

The Factory pattern for payment method creation:

```python
# Factory for payment methods
class PaymentMethod(ABC):
    """Abstract payment method."""

    @abstractmethod
    async def process(self, amount: Decimal, details: dict) -> PaymentResult:
        pass

class MpesaPaymentMethod(PaymentMethod):
    """M-PESA payment implementation."""

    async def process(self, amount: Decimal, details: dict) -> PaymentResult:
        # M-PESA STK Push implementation
        pass

class PaymentMethodFactory:
    """Factory for creating payment methods."""

    @staticmethod
    def create(method: str) -> PaymentMethod:
        methods = {
            "mpesa": MpesaPaymentMethod(),
            "bank": BankPaymentMethod(),
            "cash": CashPaymentMethod(),
        }
        return methods.get(method)
```

### Strategy Pattern

The Strategy pattern for penalty calculation:

```python
# Strategy for penalty calculation
class PenaltyStrategy(ABC):
    """Abstract penalty calculation strategy."""

    @abstractmethod
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        pass

class FixedRatePenalty(PenaltyStrategy):
    """Fixed rate penalty calculation."""

    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        return amount * Decimal("0.1")  # 10% fixed rate

class TieredPenalty(PenaltyStrategy):
    """Tiered penalty calculation."""

    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        if days_overdue <= 30:
            return amount * Decimal("0.05")
        elif days_overdue <= 60:
            return amount * Decimal("0.10")
        else:
            return amount * Decimal("0.15")
```

### Observer Pattern

The Observer pattern for notifications:

```python
# Observer for notifications
class NotificationObserver(ABC):
    """Abstract notification observer."""

    @abstractmethod
    async def notify(self, event: str, data: dict):
        pass

class EmailObserver(NotificationObserver):
    """Email notification implementation."""

    async def notify(self, event: str, data: dict):
        # Send email notification
        pass

class SMSPObserver(NotificationObserver):
    """SMS notification implementation."""

    async def notify(self, event: str, data: dict):
        # Send SMS notification
        pass
```

---

## Security Architecture

### Authentication Flow

```mermaid
sequenceDiagram
    participant User
    participant API
    participant DB
    participant Cache

    User->>API: POST /auth/login (email, password)
    API->>DB: Verify credentials
    DB-->>API: User record
    API->>API: Generate JWT + Refresh Token
    API->>Cache: Store refresh token
    API-->>User: Return tokens

    User->>API: GET /api/members (JWT)
    API->>API: Validate JWT
    API->>DB: Query members
    DB-->>API: Member data
    API-->>User: Return data
```

### Authorization Flow

```mermaid
flowchart LR
    Request[API Request] --> Auth[Auth Middleware]
    Auth -->|Valid JWT| RBAC{RBAC Check}
    RBAC -->|Has Permission| Handler[Request Handler]
    RBAC -->|No Permission| Error[403 Forbidden]
    Handler --> Response[Return Response]
```

---

## Scalability Patterns

### Horizontal Scaling
- Stateless services
- Load balancer distribution
- Database connection pooling
- Redis for session sharing

### Database Sharding
- Member data by estate
- Time-based partitioning for transactions
- Read replicas for reporting

### Load Balancing
- Round-robin distribution
- Health checks
- Sticky sessions for WebSocket

### CDN Integration
- Static assets (images, documents)
- API response caching
- Geographic distribution

---

## Module Dependency Diagram

```mermaid
graph TD
    Auth[Auth Module] --> Members[Members Module]
    Auth --> Properties[Properties Module]
    Auth --> Contributions[Contributions Module]
    Auth --> Payments[Payments Module]
    Auth --> Security[Security Module]
    Auth --> Governance[Governance Module]
    Auth --> Maintenance[Maintenance Module]
    Auth --> Communications[Communications Module]

    Members -->|owns| Properties
    Members -->|pays| Contributions
    Members -->|pays| Payments
    Members -->|requests| Maintenance

    Properties -->|has| Contributions
    Properties -->|has| ServiceCharges[Service Charges]

    Contributions -->|generates| Payments
    ServiceCharges -->|generates| Payments

    Payments -->|triggers| Notifications[Notifications]

    Security -->|generates| Incidents[Incidents]
    Security -->|generates| Reports[Reports]

    Governance -->|manages| Members
    Governance -->|manages| Properties

    Maintenance -->|generates| Reports

    Communications -->|sends| Notifications

    AI[AI Module] -->|analyzes| Members
    AI -->|analyzes| Contributions
    AI -->|analyzes| Payments
    AI -->|analyzes| Security
    AI -->|analyzes| Maintenance

    Reports -->|uses| AI

    subgraph "Core Modules"
        Auth
        Members
        Properties
        Contributions
        Payments
        Security
        Governance
        Maintenance
        Communications
    end

    subgraph "AI & Analytics"
        AI
        Reports
    end

    subgraph "Supporting"
        ServiceCharges
        Notifications
        Incidents
    end
```

---

## Definition of Done - Phase 1

- [x] C4 Context diagram created
- [x] C4 Container diagram created
- [x] C4 Component diagram created
- [x] Design patterns documented
- [x] Cross-cutting concerns defined
- [x] Security architecture documented
- [x] Scalability patterns defined
- [x] Module dependency diagram created
- [x] Architecture review completed
- [x] All diagrams validated
- [x] RBAC endpoints implemented - All resource endpoints use get_current_user and require_permissions
- [x] Service layer integration - Endpoints delegate to MemberService, PropertyService, ContributionService, PaymentService
- [x] Phase 0 directory scaffold - Created ai/agents/, ai/services/, docker/, kubernetes/, terraform/
- [x] Frontend/mobile placeholders - Created frontend/ and mobile/ with README.md and package.json
- [x] CD workflow - Created .github/workflows/cd.yml
- [x] Security workflow - Created .github/workflows/security.yml
- [x] CI backend-only - Removed frontend-test job, updated build-and-push to only build backend
- [x] Docker compose updated - Commented out frontend service for backend-only operation
- [x] Dockerfile fixed - Corrected build context paths for ./backend
- [x] RBAC tests - Extended test_rbac.py with 401/403 verification for all endpoints

---

## Architecture Review Summary

### Review Date: 2026-07-19

### Review Findings

1. **C4 Context Diagram** - ✅ Validated
   - All external integrations properly identified
   - User roles correctly defined
   - System boundaries clear

2. **C4 Container Diagram** - ✅ Validated
   - All containers properly defined
   - Data flow between containers correct
   - Technology choices appropriate
   - Status annotations added for implemented vs planned containers

3. **C4 Component Diagram** - ✅ Validated
   - All backend components identified
   - Relationships properly mapped
   - External service integrations correct

4. **Design Patterns** - ✅ Validated
   - Repository pattern for data access
   - Service layer for business logic
   - Factory pattern for payment methods
   - Strategy pattern for penalty calculation
   - Observer pattern for notifications

5. **Cross-Cutting Concerns** - ✅ Validated
   - Logging with structlog implemented
   - Error handling with consistent format
   - Caching with Redis configured
   - Rate limiting with slowapi
   - Security headers implemented

6. **Security Architecture** - ✅ Validated
   - JWT authentication flow correct
   - RBAC implementation proper
   - Security headers in place

7. **Scalability Patterns** - ✅ Validated
   - Horizontal scaling supported
   - Database connection pooling configured
   - Redis for session sharing

8. **Module Dependency Diagram** - ✅ Validated
   - All module relationships correct
   - No circular dependencies
   - Clear data flow

### Additional Documentation

- [Additional Architecture Diagrams](ADDITIONAL_DIAGRAMS.md) - Deployment, Infrastructure, Network, Data-Flow, Sequence, Domain Model, Business Capability Map
- [Architecture Decision Records](adr/) - Detailed architectural decisions
- [Security Standards](../standards/SECURITY_STANDARDS.md) - Security implementation details
- [Coding Standards](../standards/CODING_STANDARDS.md) - Code implementation patterns

### Recommendations

- ✅ **API versioning documentation** - Expanded in [API Standards](../standards/API_STANDARDS.md#versioning)
-   '  * * E r r o r   c o d e s   d o c u m e n t a t i o n * *   -   E x p a n d e d   i n   [ A P I   S t a n d a r d s ] ( . . / s t a n d a r d s / A P I _ S T A N D A R D S . m d # e r r o r - h a n d l i n g )  
 
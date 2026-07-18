# Phase 1 - Enterprise Architecture

## C4 Model Diagrams

### Context Diagram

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

```mermaid
graph TB
    subgraph "Estate Manager"
        Web[Web Application<br/>Next.js 15]
        Mobile[Mobile Application<br/>React Native]
        API[API Application<br/>FastAPI]
        AI[AI Services<br/>Python]
        DB[(PostgreSQL 15)]
        Cache[(Redis 7)]
        Storage[(Object Storage<br/>MinIO/S3)]
    end
    
    Web -->|HTTPS| API
    Mobile -->|HTTPS| API
    API -->|SQL| DB
    API -->|Cache| Cache
    API -->|Files| Storage
    AI -->|SQL| DB
    AI -->|Cache| Cache
    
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
```python
# Abstract repository for data access
class BaseRepository:
    def get(self, id: int) -> Optional[ModelType]:
        pass
    
    def get_all(self, filters: dict) -> List[ModelType]:
        pass
    
    def create(self, data: CreateSchema) -> ModelType:
        pass
    
    def update(self, id: int, data: UpdateSchema) -> ModelType:
        pass
    
    def delete(self, id: int) -> bool:
        pass
```

### Service Layer Pattern
```python
# Service layer for business logic
class MemberService:
    def __init__(self, repository: MemberRepository):
        self.repository = repository
    
    def create_member(self, data: MemberCreate) -> Member:
        # Business logic here
        return self.repository.create(data)
    
    def calculate_balance(self, member_id: int) -> Decimal:
        # Complex calculation logic
        pass
```

### Factory Pattern
```python
# Factory for payment methods
class PaymentFactory:
    @staticmethod
    def create(method: str) -> PaymentProcessor:
        if method == "mpesa":
            return MpesapaymentProcessor()
        elif method == "bank":
            return BankPaymentProcessor()
        elif method == "cash":
            return CashPaymentProcessor()
        else:
            raise ValueError(f"Unknown payment method: {method}")
```

### Strategy Pattern
```python
# Strategy for penalty calculation
class PenaltyStrategy(ABC):
    @abstractmethod
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        pass

class DailyPenalty(PenaltyStrategy):
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        return amount * Decimal("0.001") * days_overdue

class MonthlyPenalty(PenaltyStrategy):
    def calculate(self, amount: Decimal, days_overdue: int) -> Decimal:
        return amount * Decimal("0.05")
```

### Observer Pattern
```python
# Observer for notifications
class NotificationObserver(ABC):
    @abstractmethod
    async def notify(self, event: Event) -> None:
        pass

class EmailNotification(NotificationObserver):
    async def notify(self, event: Event) -> None:
        # Send email
        pass

class SMSNotification(NotificationObserver):
    async def notify(self, event: Event) -> None:
        # Send SMS
        pass
```

---

## Cross-Cutting Concerns

### Logging Strategy
```python
import structlog

logger = structlog.get_logger()

def log_request(request: Request, response: Response):
    logger.info(
        "request_completed",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration=response.headers.get("X-Response-Time"),
        user_id=get_current_user_id()
    )
```

### Error Handling
```python
class AppException(Exception):
    def __init__(self, message: str, code: str, status: int = 400):
        self.message = message
        self.code = code
        self.status = status

@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status,
        content={
            "success": False,
            "data": None,
            "message": exc.message,
            "errors": [{"code": exc.code}]
        }
    )
```

### Caching Strategy
```python
from functools import lru_cache
import redis.asyncio as redis

class CacheService:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    async def get_cached(self, key: str) -> Optional[Any]:
        cached = await self.redis.get(key)
        return json.loads(cached) if cached else None
    
    async def set_cached(self, key: str, value: Any, ttl: int = 3600):
        await self.redis.setex(key, ttl, json.dumps(value))
```

### Rate Limiting
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.get("/api/members")
@limiter.limit("100/minute")
async def get_members(request: Request):
    # Endpoint logic
    pass
```

### Circuit Breaker
```python
from pybreaker import CircuitBreaker

breaker = CircuitBreaker(fail_max=5, reset_timeout=60)

@breaker
async def call_external_api():
    # External API call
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
- [ ] Architecture review completed
- [ ] All diagrams validated
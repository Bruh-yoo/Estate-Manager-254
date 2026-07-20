# 17 - QuickBooks Import

## ✅ STATUS: PHASE 2 IN PROGRESS

**Decision Date**: 2026-07-20  
**Started**: Phase 2, Week 3  
**Progress**: OAuth and GL mapping complete

### Blockers (Previously in Phase 1) - ✅ RESOLVED
- [x] Finance module with GL accounts
- [x] OAuth2 framework
- [x] Transaction logging framework
- [x] Celery job scheduler

---

## Objective
Build QuickBooks integration for financial data synchronization and reconciliation.

## Tasks - Week 3 Complete

### 1. OAuth2 Authentication ✅
- [x] QuickBooks OAuth2 flow
- [x] Token management
- [x] Token refresh
- [x] Scope management (GL access, transaction access)

### 2. GL Account Mapping ✅
- [x] Map QB GL accounts to Estate Manager accounts
- [x] Support multi-account mapping
- [x] Pre-configured mappings for Kenyan estates
- [x] Validation rules

### 3. Transaction Import (Pending)
- [ ] Import transactions from QB
- [ ] Support expense, income, transfer types
- [ ] Map QB transaction types to system types
- [ ] Deduplication logic

### 4. Reconciliation Engine (Pending)
- [ ] Reconcile QB balances with Estate Manager
- [ ] Identify discrepancies
- [ ] Generate reconciliation reports
- [ ] Manual reconciliation workflow

### 5. Sync Management (Pending)
- [ ] Automatic sync scheduling
- [ ] Manual sync triggers
- [ ] Sync history tracking
- [ ] Conflict resolution

---

## Deliverables - Week 3 Complete

- [x] QuickBooks OAuth2 client (`quickbooks/oauth.py`)
- [x] GL account mapping service (`quickbooks/gl_mapping.py`)
- [x] QuickBooks API endpoints (`/api/v1/quickbooks/`)

---

## Technology Stack

- QuickBooks Online API
- OAuth2 (httpx)
- FastAPI
- PostgreSQL
- Backend API (database access)

---

## Implementation Details

### File Structure
```
quickbooks/
├── __init__.py (exports all components)
├── oauth.py (158 lines) - OAuth2 client
├── gl_mapping.py (162 lines) - Account mapping
└── README.md (updated)
```

### Pre-configured Mappings

| QB Account | Estate Category | Type |
|------------|-----------------|------|
| Maintenance Fees | maintenance | Income |
| Service Charges | service_charges | Income |
| Late Payment Penalties | penalties | Income |
| Security Services | security | Expense |
| Maintenance Contractor | maintenance | Expense |
| Utilities | utilities | Expense |
| Insurance | insurance | Expense |
| Administrative Expenses | administrative | Expense |

### API Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/quickbooks/auth-url` | GET | Generate OAuth URL |
| `/api/v1/quickbooks/sync` | POST | Trigger sync |
| `/api/v1/quickbooks/accounts` | GET | List mapped accounts |

### Usage
```python
from quickbooks.oauth import qb_oauth
from quickbooks.gl_mapping import gl_mapping_service

# Get authorization URL
auth_url = qb_oauth.get_authorization_url(state="random_state")

# Exchange code for token
token = await qb_oauth.exchange_code_for_token(code="auth_code")

# Map a transaction
transaction = {"account_id": "400", "amount": 50000}
mapped = gl_mapping_service.map_transaction(transaction)
```

---

**Document Updated**: 2026-07-20  
**Authority**: Enterprise Architecture Board  
**Classification**: Internal - Technical Planning
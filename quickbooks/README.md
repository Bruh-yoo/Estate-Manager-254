# QuickBooks Integration Module

**Status**: Deferred to Phase 2  
**Phase**: 17 - QuickBooks Import  
**Priority**: High (financial integration)

## Overview

This module handles OAuth2 authentication with QuickBooks Online and syncs financial data bidirectionally.

## Planned Components

### 1. OAuth2 Authentication
- QuickBooks OAuth flow
- Token management
- Token refresh
- Scope management (GL access, transaction access)

### 2. GL Account Mapping
- Map QB GL accounts to Estate Manager accounts
- Support multi-account mapping
- Mapping templates
- Validation rules

### 3. Transaction Import
- Import transactions from QB
- Support expense, income, transfer types
- Map QB transaction types to system types
- Deduplication logic

### 4. Reconciliation Engine
- Reconcile QB balances with local DB
- Identify discrepancies
- Generate reconciliation reports
- Manual reconciliation workflow

### 5. Sync Management
- Automatic sync scheduling
- Manual sync triggers
- Sync history tracking
- Conflict resolution

### 6. API Endpoints
- GET `/api/v1/quickbooks/auth` - Start OAuth flow
- GET `/api/v1/quickbooks/accounts` - List QB accounts
- POST `/api/v1/quickbooks/sync` - Trigger sync
- GET `/api/v1/quickbooks/sync-history` - Sync history

## Implementation Plan (Phase 2)

See `17_QuickBooks_Import.md` for detailed specification.

## Dependencies

- QuickBooks Online API
- OAuth2 library
- backend API (database access)

## Note

This module is currently deferred and will be implemented in Phase 2. Documentation is complete; implementation will begin after core backend modules.

# Estate Manager Database Migration & Modernization Project

## Version 1.0

**Project Status:** Implementation Phase

---

## EXECUTIVE SUMMARY

This project transforms the Excel-based estate management system into a modern PostgreSQL database foundation. The work packages below structure the migration into manageable deliverables.

## WORK PACKAGE 1 — Workbook Reverse Engineering (IN PROGRESS)

### Sheets Analyzed:
- `Consolidated Contrib Status (2)` - Main summary worksheet with compliance statistics
- `2nd 160K Details` - Payment installment tracking for second contribution scheme
- `Non-allocated Receipts` - Unmatched payments requiring allocation
- `1st 160K` - Payment history for first contribution scheme

### Key Business Rules Identified:
- Two contribution schemes: "1st 160K" (KSh 160,000 target) and "2nd 160K" (KSh 208,000 target)
- Penalty calculation: Daily compound interest at 0.025% monthly (0.0008219 daily)
- Penalty cap: 30% of principal amount
- Zone system: 7 zones identified (Zone 1-7)
- Resident categorization: 'R' = Resident, 'V' = Non-resident

## WORK PACKAGE 2 — Excel-to-Database Mapping Specification

### Sheet: Consolidated Contrib Status (2) → contributions_summary_view

| Excel Column | Target Field | Data Type | Notes |
|-------------|------------|-----------|-------|
| PLOT | plot_number | string | Unique plot identifier |
| NAMES ON THE TITLE | owner_name | string | Legal owner name |
| OLD 160K Balance | old_160k_balance | numeric(12,2) | May show 'paid' status |
| Service Charge Balance | service_charge_balance | numeric(12,2) | Monthly from Aug 2016 |
| New160K Balance | new_160k_balance | numeric(12,2) | From 2nd 160K sheet |
| Total Amount Owing | total_owing | numeric(12,2) | Sum of all balances |
| Zone | zone_id | integer | References zones.id |

### Sheet: 1st 160K & 2nd 160K → contribution_installments

| Excel Column | Target Field | Data Type | Notes |
|-------------|------------|-----------|-------|
| PLOT | plot_number | string | References plots.plot_number |
| Deposit Date | deposit_date | date | Payment date |
| Rcpt Num | receipt_number | string | Payment receipt reference |
| Amt Paid | amount_paid | numeric(12,2) | Payment amount |

## WORK PACKAGE 3 — PostgreSQL Database Design

### Core Tables (Implemented)

#### Members Table
- Handles plot owners and residents
- Tracks communication preferences
- Links to plots via ownership relationship

#### Plots Table
- Stores plot/parcel information
- Tracks zone assignment
- Links to contribution/service charge records

#### Contributions Table
- First and second contribution tracking
- Payment status management
- Penalty calculation fields

#### Payments Table
- Payment records with method tracking
- M-PESA integration support
- Receipt and reference management

#### Service Charges Table
- Recurring monthly charges
- Balance carry-forward logic
- Status tracking (pending/paid/overdue)

#### Expenses Table
- Estate operating expenses
- Category classification
- Approval workflow

### Phase 2 Tables (Financial Accounting)

#### GL Accounts
- Chart of accounts
- Balance tracking
- Account categorization

#### Transactions
- Double-entry bookkeeping
- Debit/credit entries
- Reconciliation tracking

#### Reconciliations
- Monthly account reconciliation
- Bank statement matching
- Difference tracking

## WORK PACKAGE 4 — SQL Package

### Initial Schema Definition

```sql
-- File: schema/core_tables.sql
-- Core tables with constraints and indexes
```

### Planned Tables Structure:
- [ ] members (UUID primary key, indexes on phone/email)
- [ ] plots (Integer primary key, unique plot_number)
- [ ] zones (Zone definitions)
- [ ] contribution_plans (Template definitions)
- [ ] contributions (Payment tracking)
- [ ] service_charge_plans (Service charge templates)
- [ ] service_charges (Recurring charges)
- [ ] expense_categories (Classification)
- [ ] expenses (Operating costs)
- [ ] gl_accounts (General ledger)
- [ ] transactions (Double-entry)
- [ ] reconciliations (Monthly closing)
- [ ] payments (Payment records)

## WORK PACKAGE 5 — Alembic Migrations

Migration files to be created in `database/migrations/`:
- [ ] 20241101_01_initial_schema.py
- [ ] 20241101_02_contribution_plans.py
- [ ] 20241101_03_zones.py
- [ ] 20241101_04_seed_data.py

## WORK PACKAGE 6 — SQLAlchemy Models (COMPLETE)

Models exist in `backend/app/models/finance.py`:
- [x] ContributionPlan
- [x] Contribution
- [x] Payment
- [x] MPESTATransaction
- [x] ServiceChargePlan
- [x] ServiceCharge
- [x] ExpenseCategory
- [x] Expense
- [x] GLAccount
- [x] Transaction
- [x] Reconciliation
- [x] TrialBalance
- [x] CashFlowForecast

## WORK PACKAGE 7 — Pydantic Schemas (PENDING)

To be created in `backend/app/schemas/finance.py`:
- [ ] ContributionPlanCreate/Update/Read
- [ ] ContributionCreate/Update/Read
- [ ] PaymentCreate/Update/Read
- [ ] ServiceChargeCreate/Update/Read
- [ ] ExpenseCreate/Update/Read
- [ ] GLAccountCreate/Update/Read
- [ ] TransactionCreate/Update/Read

## WORK PACKAGE 8 — Seed Data (IN PROGRESS)

Seed script location: `database/seed/kenyan_estate_data.py`

### Data Categories:
- [ ] Zones (7 records)
- [ ] Contribution Plans (3 records)
- [ ] Service Charge Plans (2 records)
- [ ] Expense Categories (10 records)
- [ ] GL Accounts (chart of accounts)
- [ ] Sample Members (optional)
- [ ] Sample Plots (optional)

## WORK PACKAGE 9 — Testing Database

Docker configuration in `docker-compose.yml`:
```yaml
postgres:
  image: postgres:15-alpine
  environment:
    POSTGRES_DB: estate_manager_test
    POSTGRES_USER: estate_user
    POSTGRES_PASSWORD: estate_pass
```

## WORK PACKAGE 10 — Database Design Document

Complete documentation in `docs/DATABASE_DESIGN.md`

---

## REPOSITORY STRUCTURE

```
database/
├── analysis/           # Sheet analysis reports
├── mapping/            # Excel-to-DB mapping configs
├── schema/             # SQL DDL scripts
├── migrations/         # Alembic migration files
├── orm/                # SQLAlchemy models (symlink to backend/app/models/)
├── schemas/            # Pydantic schemas (symlink to backend/app/schemas/)
├── seed/               # Seed data scripts
├── fixtures/           # Test data fixtures
├── views/              # Database views
├── functions/          # Stored functions
├── procedures/         # Stored procedures
├── tests/              # Database tests
├── docs/               # Design documentation
├── erd/                # Entity relationship diagrams
├── scripts/            # Utility scripts
├── docker/             # Docker configurations
└── ci/                 # CI integration
```

## IMPLEMENTATION ROADMAP

### Phase A — Workbook Reverse Engineering
- [x] Analyze "Consolidated Contrib Status (2)" sheet
- [x] Analyze "2nd 160K Details" sheet
- [x] Analyze "Non-allocated Receipts" sheet
- [x] Analyze "1st 160K" sheet
- [ ] Create sheet analysis report

### Phase B — Excel-to-Database Mapping
- [x] Define mapping configuration in excel/mapping_engine.py
- [ ] Create contribution installments mapping
- [ ] Create non-allocated receipts mapping
- [ ] Create data validation rules

### Phase C — SQL & ORM Implementation
- [x] Models already exist in backend/app/models/finance.py
- [ ] Create initial migration
- [ ] Add missing tables (zones, ownership tracking)
- [ ] Create seed data

### Phase D — Testing & Documentation
- [ ] Create Docker test database
- [ ] Write test fixtures
- [ ] Generate ERD diagrams
- [ ] Complete design documentation
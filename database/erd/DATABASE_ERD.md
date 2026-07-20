# Estate Manager Database Entity Relationship Diagram

## Overview

This document provides the Entity Relationship Diagram (ERD) for the Estate Manager database, based on analysis of the Excel workbook and existing SQLAlchemy models.

## Mermaid ERD

```mermaid
erDiagram
    members ||--o{ plot_owners : "has"
    plots ||--o{ plot_owners : "owned by"
    members ||--o{ tenants : "rents"
    plots ||--o{ tenants : "occupied by"
    plots }|--|| zones : "located in"
    members ||--o{ contributions : "owes"
    plots ||--o{ contributions : "for"
    contribution_plans ||--o{ contributions : "defines"
    members ||--o{ payments : "makes"
    contributions ||--o{ payments : "for"
    plots ||--o{ service_charges : "billed"
    service_charge_plans ||--o{ service_charges : "defines"
    operators ||--o{ expense_categories : "manages"
    expense_categories ||--o{ expenses : "classifies"
    gl_accounts ||--o{ transactions : "records"
    users ||--o{ transactions : "creates"
    users ||--o{ reconciliations : "performs"
    gl_accounts ||--o{ reconciliations : "reconciles"
    users ||--o{ trial_balances : "generates"
    users ||--o{ cash_flow_forecasts : "projects"

    members {
        uuid id PK
        string first_name
        string last_name
        string phone_number
        string email
        string kra_pin
        string national_id
        integer family_size
        string status
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    plots {
        integer id PK
        string plot_number UK
        string block
        numeric size_sq_m
        string category
        string status
        integer zone_id FK
        datetime created_at
    }

    zones {
        integer id PK
        string name
        string code UK
        string description
        boolean is_active
    }

    contribution_plans {
        integer id PK
        string name
        string contribution_type
        numeric base_amount
        numeric discount_rate
        numeric penalty_rate
        numeric penalty_cap
        boolean is_active
    }

    contributions {
        integer id PK
        integer plan_id FK
        integer plot_id FK
        uuid member_id FK
        date due_date
        numeric amount_due
        numeric amount_paid
        numeric penalty_applied
        numeric carry_forward
        string status
    }

    payments {
        integer id PK
        uuid member_id FK
        integer contribution_id FK
        numeric amount
        date payment_date
        string payment_method
        string status
    }

    service_charge_plans {
        integer id PK
        string name
        numeric base_amount
        date effective_from
        date effective_to
        boolean is_active
    }

    service_charges {
        integer id PK
        integer plan_id FK
        integer plot_id FK
        date billing_period
        numeric amount_due
        numeric amount_paid
        string status
    }

    expense_categories {
        integer id PK
        string name
        string code UK
        numeric budgeted_amount
    }

    expenses {
        integer id PK
        integer category_id FK
        string vendor_name
        numeric amount
        date expense_date
        string status
    }

    gl_accounts {
        integer id PK
        string code UK
        string name
        string account_type
        numeric balance
    }

    transactions {
        integer id PK
        integer gl_account_id FK
        date date
        numeric amount
        string transaction_type
        string reference
        string source
    }

    reconciliations {
        integer id PK
        integer gl_account_id FK
        date reconciliation_date
        numeric book_balance
        numeric bank_balance
        numeric difference
    }

    trial_balances {
        integer id PK
        date as_of_date
        numeric total_debits
        numeric total_credits
        boolean is_balanced
    }

    cash_flow_forecasts {
        integer id PK
        date forecast_date
        numeric projected_inflows
        numeric projected_outflows
        numeric projected_closing_balance
    }
```

## Table Descriptions

### Core Tables

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `members` | Estate members/owners | id (UUID), phone_number, email, status |
| `plots` | Property/parcel records | id, plot_number, zone_id, status |
| `zones` | Estate area classification | id, name, code (7 zones total) |
| `plot_owners` | Ownership linking table | plot_id + member_id composite PK |

### Financial Tables

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `contribution_plans` | Payment plan templates | contribution_type (first/second/monthly) |
| `contributions` | Member contribution tracking | amount_due, amount_paid, penalty_applied |
| `payments` | Payment records | amount, payment_date, payment_method |
| `service_charge_plans` | Service charge templates | base_amount, rate_per_sq_m |
| `service_charges` | Recurring charge bills | billing_period, amount_due/paid |

### Accounting Tables (Phase 2)

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `gl_accounts` | Chart of accounts | code, account_type, balance |
| `transactions` | Double-entry journal | debit/credit, reference |
| `reconciliations` | Monthly reconciliations | book_balance, bank_balance |
| `trial_balances` | Point-in-time balances | as_of_date, is_balanced |

## Business Rules from Excel

### Contribution Schemes
- **First 160K**: Target amount KSh 160,000 with 10% discount deadline
- **Second 160K**: Target amount KSh 208,000 with similar discount structure
- **Service Charge**: KSh 500/month per plot since Aug 2016

### Penalty Calculations
- Daily compound interest rate: 0.025% monthly = 0.0008219 daily
- Maximum penalty cap: 30% of principal amount

### Zone System
Based on Excel analysis, 7 zones exist for plot organization:
1. Zone 1 - Main estate area near gate
2. Zone 2 - Secondary area corner plots
3. Zone 3 - Mid estate area
4. Zone 4 - Tertiary interior area
5. Zone 5 - Far estate area
6. Zone 6 - New development
7. Zone 7 - Unsold/unallocated

### Compliance Categories
- **COMPLIANT**: Total outstanding = 0
- **OWING <= 100K**: Outstanding ≤ 100,000 KSh
- **OWING > 100K**: Outstanding > 100,000 KSh

## Indexes

Critical indexes for query performance:
- `idx_plots_zone_status` - Zone and status queries
- `idx_contributions_plot_status` - Contribution lookup by plot
- `idx_payments_date_status` - Payment date range queries
- `idx_gl_account_type_active` - Account type filtering
- `idx_transaction_account_date` - Transaction by account/date

## Views

Based on Excel sheets, these views should be created:
1. `contribution_status_summary` - Mirrors Consolidated Contrib Status (2)
2. `residents_non_residents_analysis` - Compliance breakdown
3. `zone_collection_summary` - Zone-wise totals
4. `monthly_collection_trend` - Payment trends over time
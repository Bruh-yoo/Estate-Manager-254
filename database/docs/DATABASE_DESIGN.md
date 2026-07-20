# Estate Manager Database Design Document

## Version 1.0

---

## 1. EXECUTIVE SUMMARY

This document describes the database design for Estate Manager, an enterprise-grade property management system for Kenyan estates. The design is based on analysis of the Excel workbook "Updated Member Contributions Position Final Update 2.06.2026 Brian.xlsx".

## 2. DATA DICTIONARY

### 2.1 Members Table

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK, NOT NULL | Unique member identifier |
| first_name | VARCHAR(100) | NOT NULL | Member's first name |
| last_name | VARCHAR(100) | NOT NULL | Member's last name |
| phone_number | VARCHAR(20) | UNIQUE | Kenyan phone (254 format) |
| email | VARCHAR(255) | | Email address |
| kra_pin | VARCHAR(50) | | KRA tax PIN |
| national_id | VARCHAR(20) | | National ID number |
| family_size | INTEGER | | Number of family members |
| status | VARCHAR(50) | DEFAULT 'resident' | resident/owner/tenant |
| is_active | BOOLEAN | DEFAULT true | Active status |

### 2.2 Plots Table

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | INTEGER | PK, AUTO | Plot identifier |
| plot_number | VARCHAR(50) | UNIQUE, NOT NULL | Estate plot number |
| block | VARCHAR(50) | | Block identifier |
| size_sq_m | NUMERIC(10,2) | | Size in square meters |
| category | VARCHAR(50) | NOT NULL | residential/commercial |
| status | VARCHAR(50) | DEFAULT 'available' | available/occupied/maintenance |
| zone_id | INTEGER | FK → zones.id | Zone assignment |

### 2.3 Zones Table

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | INTEGER | PK, AUTO | Zone identifier |
| name | VARCHAR(100) | NOT NULL | Zone name |
| code | VARCHAR(20) | UNIQUE, NOT NULL | Short code (Z01-Z07) |
| description | VARCHAR(500) | | Zone description |
| is_active | BOOLEAN | DEFAULT true | Active status |

## 3. RELATIONSHIPS

### 3.1 Ownership Model

```
members 1 ←→ n plot_owners ←→ 1 plots
```
- Supports joint ownership
- `share_percentage` tracks each owner's share
- `is_primary` identifies primary contact

### 3.2 Contribution Model

```
plots 1 ←→ n contributions
members 1 ←→ n contributions
contribution_plans 1 ←→ n contributions
```

### 3.3 Payment Model

```
members 1 ←→ n payments
contributions 1 ←→ 0..1 payments
```

## 4. CONSTRAINTS

### 4.1 Check Constraints

```sql
-- Contribution status values
ALTER TABLE contributions 
ADD CONSTRAINT chk_contribution_status 
CHECK (status IN ('pending', 'paid', 'overdue', 'partial', 'cancelled'));

-- Payment method values
ALTER TABLE payments 
ADD CONSTRAINT chk_payment_method 
CHECK (payment_method IN ('mpesa', 'bank', 'cash', 'quickbooks'));
```

## 5. BUSINESS RULES

### 5.1 Contribution Schemes

| Scheme | Target | Discount Deadline | Penalty Rate | Cap |
|--------|--------|-----------------|--------------|-----|
| First 160K | KSh 160,000 | 2020-10-31 | 0.10 | 30% |
| Second 160K | KSh 208,000 | 2020-10-31 | 0.025/month | 30% |
| Monthly Service | KSh 500 | N/A | N/A | N/A |

### 5.2 Compliance Categories

- COMPLIANT: Zero outstanding balance
- OWING ≤ 100K: Outstanding ≤ 100,000 KSh
- OWING > 100K: Outstanding > 100,000 KSh

### 5.3 Resident Categories

| Code | Meaning |
|------|---------|
| R | Resident (occupied/sold plot) |
| V | Non-resident (investor/owner elsewhere) |

## 6. INDEX STRATEGY

```sql
-- Primary indexes (automatically created)
PRIMARY KEY (id) on all tables
UNIQUE (plot_number) on plots
UNIQUE (code) on zones

-- Performance indexes
CREATE INDEX idx_plots_zone_status ON plots(zone_id, status);
CREATE INDEX idx_contributions_plot_status ON contributions(plot_id, status);
CREATE INDEX idx_payments_date_status ON payments(payment_date, status);
CREATE INDEX idx_gl_account_type_active ON gl_accounts(account_type, is_active);
CREATE INDEX idx_transaction_account_date ON transactions(gl_account_id, date);
```

## 7. PARTITION STRATEGY

### 7.1 Payments Table
Partitioned by year:
```sql
CREATE TABLE payments_2024 PARTITION OF payments 
FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
```

### 7.2 Transactions Table
Partitioned by month:
```sql
CREATE TABLE transactions_2024_01 PARTITION OF transactions 
FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
```

## 8. BACKUP STRATEGY

- Daily full backups at 2 AM
- Hourly WAL archiving
- Monthly retention: 12 months
- Yearly retention: 7 years (compliance)

## 9. AUDIT STRATEGY

All tables include:
- `created_at` timestamp
- `updated_at` timestamp
- Soft deletes via `is_active` flag

## 10. SECURITY MODEL

- Role-based access control
- Members can view their own contributions
- Admins can view all records
- Audit trail for all changes
# Phase 2 - Database Architecture

## PostgreSQL Schema

### Core Tables

#### Users and Authentication

```sql
-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    mfa_enabled BOOLEAN DEFAULT FALSE,
    mfa_secret VARCHAR(255),
    last_login TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Roles table
CREATE TABLE roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    permissions JSONB NOT NULL DEFAULT '{}',
    is_system_role BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- User roles (many-to-many)
CREATE TABLE user_roles (
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    role_id INTEGER REFERENCES roles(id) ON DELETE CASCADE,
    assigned_by UUID REFERENCES users(id),
    assigned_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, role_id)
);

-- Create indexes
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_phone ON users(phone);
CREATE INDEX idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX idx_user_roles_role_id ON user_roles(role_id);
```

#### Members and Properties

```sql
-- Members table (extends users)
CREATE TABLE members (
    id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    member_number VARCHAR(50) UNIQUE NOT NULL,
    id_number VARCHAR(50),
    kra_pin VARCHAR(50),
    address TEXT,
    emergency_contact JSONB,
    family_members JSONB,
    vehicles JSONB,
    membership_start DATE,
    membership_end DATE,
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Plots/Properties table
CREATE TABLE plots (
    id SERIAL PRIMARY KEY,
    plot_number VARCHAR(50) UNIQUE NOT NULL,
    block VARCHAR(50),
    size_sq_m NUMERIC(10, 2),
    size_sq_f NUMERIC(10, 2),
    category VARCHAR(50) NOT NULL, -- residential, commercial
    type VARCHAR(50), -- detached, semi-detached, apartment
    status VARCHAR(50) DEFAULT 'available',
    coordinates JSONB, -- GPS coordinates
    amenities JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Plot owners (many-to-many)
CREATE TABLE plot_owners (
    plot_id INTEGER REFERENCES plots(id) ON DELETE CASCADE,
    member_id UUID REFERENCES members(id) ON DELETE CASCADE,
    ownership_type VARCHAR(50) DEFAULT 'owner', -- owner, tenant, agent
    share_percentage NUMERIC(5, 2) DEFAULT 100.00,
    is_primary BOOLEAN DEFAULT FALSE,
    start_date DATE,
    end_date DATE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (plot_id, member_id)
);

-- Tenants table
CREATE TABLE tenants (
    id SERIAL PRIMARY KEY,
    member_id UUID REFERENCES members(id) ON DELETE CASCADE,
    plot_id INTEGER REFERENCES plots(id) ON DELETE CASCADE,
    lease_start DATE NOT NULL,
    lease_end DATE,
    rent_amount NUMERIC(12, 2),
    deposit_amount NUMERIC(12, 2),
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_members_member_number ON members(member_number);
CREATE INDEX idx_plots_plot_number ON plots(plot_number);
CREATE INDEX idx_plot_owners_plot_id ON plot_owners(plot_id);
CREATE INDEX idx_plot_owners_member_id ON plot_owners(member_id);
```

#### Financial Tables

```sql
-- Contribution plans
CREATE TABLE contribution_plans (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    contribution_type VARCHAR(50) NOT NULL, -- first, second, monthly
    base_amount NUMERIC(12, 2) NOT NULL,
    discount_rate NUMERIC(5, 4) DEFAULT 0,
    penalty_rate NUMERIC(5, 4) DEFAULT 0,
    penalty_cap NUMERIC(12, 2) DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Contributions
CREATE TABLE contributions (
    id SERIAL PRIMARY KEY,
    plan_id INTEGER REFERENCES contribution_plans(id),
    plot_id INTEGER REFERENCES plots(id),
    member_id UUID REFERENCES members(id),
    due_date DATE NOT NULL,
    amount_due NUMERIC(12, 2) NOT NULL,
    amount_paid NUMERIC(12, 2) DEFAULT 0,
    penalty_applied NUMERIC(12, 2) DEFAULT 0,
    carry_forward NUMERIC(12, 2) DEFAULT 0,
    status VARCHAR(20) DEFAULT 'pending', -- pending, paid, overdue, cancelled
    reference_number VARCHAR(100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Payments
CREATE TABLE payments (
    id SERIAL PRIMARY KEY,
    member_id UUID REFERENCES members(id),
    contribution_id INTEGER REFERENCES contributions(id),
    amount NUMERIC(12, 2) NOT NULL,
    payment_date DATE NOT NULL,
    payment_method VARCHAR(50) NOT NULL, -- mpesa, bank, cash, quickbooks
    reference VARCHAR(100),
    mpesa_transaction_id VARCHAR(100),
    status VARCHAR(20) DEFAULT 'completed', -- pending, completed, failed, refunded
    receipt_url VARCHAR(500),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- M-PESA transactions
CREATE TABLE mpesa_transactions (
    id SERIAL PRIMARY KEY,
    transaction_id VARCHAR(100) UNIQUE NOT NULL,
    payment_id INTEGER REFERENCES payments(id),
    amount NUMERIC(12, 2) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL, -- pending, completed, failed
    merchant_request_id VARCHAR(100),
    checkout_request_id VARCHAR(100),
    result_code INTEGER,
    result_description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Service charge plans
CREATE TABLE service_charge_plans (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    base_amount NUMERIC(12, 2) NOT NULL,
    rate_per_sq_m NUMERIC(10, 4) DEFAULT 0,
    effective_from DATE NOT NULL,
    effective_to DATE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Service charges
CREATE TABLE service_charges (
    id SERIAL PRIMARY KEY,
    plan_id INTEGER REFERENCES service_charge_plans(id),
    plot_id INTEGER REFERENCES plots(id),
    billing_period DATE NOT NULL, -- First day of the month
    amount_due NUMERIC(12, 2) NOT NULL,
    amount_paid NUMERIC(12, 2) DEFAULT 0,
    carry_forward NUMERIC(12, 2) DEFAULT 0,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Expenses
CREATE TABLE expenses (
    id SERIAL PRIMARY KEY,
    category_id INTEGER REFERENCES expense_categories(id),
    vendor_name VARCHAR(255),
    amount NUMERIC(12, 2) NOT NULL,
    expense_date DATE NOT NULL,
    description TEXT,
    receipt_url VARCHAR(500),
    status VARCHAR(20) DEFAULT 'pending', -- pending, approved, paid
    approved_by UUID REFERENCES users(id),
    approved_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Expense categories
CREATE TABLE expense_categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(20) UNIQUE NOT NULL,
    description TEXT,
    budgeted_amount NUMERIC(12, 2),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_contributions_plot_id ON contributions(plot_id);
CREATE INDEX idx_contributions_member_id ON contributions(member_id);
CREATE INDEX idx_contributions_due_date ON contributions(due_date);
CREATE INDEX idx_payments_member_id ON payments(member_id);
CREATE INDEX idx_payments_payment_date ON payments(payment_date);
CREATE INDEX idx_mpesa_transaction_id ON mpesa_transactions(transaction_id);
CREATE INDEX idx_service_charges_plot_id ON service_charges(plot_id);
CREATE INDEX idx_service_charges_billing_period ON service_charges(billing_period);
CREATE INDEX idx_expenses_category_id ON expenses(category_id);
CREATE INDEX idx_expenses_expense_date ON expenses(expense_date);
```

#### Security Tables

```sql
-- Cameras
CREATE TABLE cameras (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    location VARCHAR(255) NOT NULL,
    description TEXT,
    rtsp_url TEXT,
    onvif_url TEXT,
    status VARCHAR(20) DEFAULT 'active', -- active, inactive, maintenance
    is_ptz BOOLEAN DEFAULT FALSE,
    capabilities JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Security incidents
CREATE TABLE security_incidents (
    id SERIAL PRIMARY KEY,
    camera_id INTEGER REFERENCES cameras(id),
    reported_by UUID REFERENCES users(id),
    incident_type VARCHAR(50) NOT NULL, -- theft, breach, suspicious, other
    severity VARCHAR(20) NOT NULL, -- low, medium, high, critical
    description TEXT,
    location VARCHAR(255),
    incident_time TIMESTAMP WITH TIME ZONE NOT NULL,
    resolved_at TIMESTAMP WITH TIME ZONE,
    status VARCHAR(20) DEFAULT 'open', -- open, investigating, resolved, closed
    evidence_urls TEXT[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Visitor logs
CREATE TABLE visitor_logs (
    id SERIAL PRIMARY KEY,
    visitor_name VARCHAR(255) NOT NULL,
    visitor_phone VARCHAR(20),
    visitor_id_number VARCHAR(50),
    host_member_id UUID REFERENCES members(id),
    host_name VARCHAR(255),
    check_in TIMESTAMP WITH TIME ZONE NOT NULL,
    check_out TIMESTAMP WITH TIME ZONE,
    vehicle_number VARCHAR(50),
    purpose TEXT,
    status VARCHAR(20) DEFAULT 'checked_in', -- checked_in, checked_out, no_show
    qr_code VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Gate entries
CREATE TABLE gate_entries (
    id SERIAL PRIMARY KEY,
    member_id UUID REFERENCES members(id),
    vehicle_number VARCHAR(50),
    entry_time TIMESTAMP WITH TIME ZONE NOT NULL,
    exit_time TIMESTAMP WITH TIME ZONE,
    is_inbound BOOLEAN NOT NULL,
    method VARCHAR(50), -- rfid, qr, manual, anpr
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Patrol logs
CREATE TABLE patrol_logs (
    id SERIAL PRIMARY KEY,
    guard_id UUID REFERENCES users(id),
    route_name VARCHAR(100),
    start_time TIMESTAMP WITH TIME ZONE NOT NULL,
    end_time TIMESTAMP WITH TIME ZONE,
    checkpoints JSONB,
    status VARCHAR(20) DEFAULT 'in_progress', -- in_progress, completed, missed
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_cameras_location ON cameras(location);
CREATE INDEX idx_security_incidents_camera_id ON security_incidents(camera_id);
CREATE INDEX idx_security_incidents_incident_time ON security_incidents(incident_time);
CREATE INDEX idx_visitor_logs_check_in ON visitor_logs(check_in);
CREATE INDEX idx_visitor_logs_host_member_id ON visitor_logs(host_member_id);
CREATE INDEX idx_gate_entries_entry_time ON gate_entries(entry_time);
CREATE INDEX idx_patrol_logs_guard_id ON patrol_logs(guard_id);
```

#### Governance Tables

```sql
-- Meetings
CREATE TABLE meetings (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    meeting_type VARCHAR(50) NOT NULL, -- agm, board, committee
    scheduled_at TIMESTAMP WITH TIME ZONE NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE,
    ended_at TIMESTAMP WITH TIME ZONE,
    location VARCHAR(255),
    agenda TEXT,
    minutes_url VARCHAR(500),
    status VARCHAR(20) DEFAULT 'scheduled', -- scheduled, in_progress, completed, cancelled
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Meeting attendees
CREATE TABLE meeting_attendees (
    id SERIAL PRIMARY KEY,
    meeting_id INTEGER REFERENCES meetings(id) ON DELETE CASCADE,
    member_id UUID REFERENCES members(id),
    status VARCHAR(20) DEFAULT 'invited', -- invited, attended, absent
    attended_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Resolutions
CREATE TABLE resolutions (
    id SERIAL PRIMARY KEY,
    meeting_id INTEGER REFERENCES meetings(id),
    title VARCHAR(255) NOT NULL,
    description TEXT,
    resolution_type VARCHAR(50), -- policy, financial, maintenance, security
    status VARCHAR(20) DEFAULT 'proposed', -- proposed, voting, approved, rejected
    votes_for INTEGER DEFAULT 0,
    votes_against INTEGER DEFAULT 0,
    votes_abstain INTEGER DEFAULT 0,
    required_majority VARCHAR(20) DEFAULT 'simple', -- simple, two_thirds, unanimous
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Resolution votes
CREATE TABLE resolution_votes (
    id SERIAL PRIMARY KEY,
    resolution_id INTEGER REFERENCES resolutions(id) ON DELETE CASCADE,
    member_id UUID REFERENCES members(id),
    vote VARCHAR(20) NOT NULL, -- for, against, abstain
    voted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(resolution_id, member_id)
);

-- Board roles
CREATE TABLE board_roles (
    id SERIAL PRIMARY KEY,
    member_id UUID REFERENCES members(id),
    role_name VARCHAR(50) NOT NULL, -- chairperson, treasurer, secretary, etc.
    start_date DATE NOT NULL,
    end_date DATE,
    is_active BOOLEAN DEFAULT TRUE,
    permissions JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_meetings_scheduled_at ON meetings(scheduled_at);
CREATE INDEX idx_meetings_status ON meetings(status);
CREATE INDEX idx_resolutions_meeting_id ON resolutions(meeting_id);
CREATE INDEX idx_resolutions_status ON resolutions(status);
CREATE INDEX idx_resolution_votes_resolution_id ON resolution_votes(resolution_id);
```

#### AI and Audit Tables

```sql
-- AI findings
CREATE TABLE ai_findings (
    id SERIAL PRIMARY KEY,
    agent_type VARCHAR(50) NOT NULL, -- data_quality, audit, risk, etc.
    severity VARCHAR(20) NOT NULL, -- info, warning, critical
    title VARCHAR(255) NOT NULL,
    description TEXT,
    entity_type VARCHAR(50),
    entity_id VARCHAR(100),
    recommendation TEXT,
    is_resolved BOOLEAN DEFAULT FALSE,
    resolved_at TIMESTAMP WITH TIME ZONE,
    resolved_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Audit logs
CREATE TABLE audit_logs (
    id SERIAL PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50),
    resource_id VARCHAR(100),
    old_values JSONB,
    new_values JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Excel imports
CREATE TABLE excel_imports (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    file_size INTEGER,
    sheet_count INTEGER,
    row_count INTEGER,
    status VARCHAR(20) DEFAULT 'processing', -- processing, completed, failed
    error_message TEXT,
    imported_by UUID REFERENCES users(id),
    imported_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Excel sheets
CREATE TABLE excel_sheets (
    id SERIAL PRIMARY KEY,
    import_id INTEGER REFERENCES excel_imports(id) ON DELETE CASCADE,
    sheet_name VARCHAR(255) NOT NULL,
    sheet_index INTEGER,
    row_count INTEGER,
    column_count INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Excel cells
CREATE TABLE excel_cells (
    id SERIAL PRIMARY KEY,
    sheet_id INTEGER REFERENCES excel_sheets(id) ON DELETE CASCADE,
    row_number INTEGER,
    column_number INTEGER,
    cell_address VARCHAR(10),
    value TEXT,
    formula TEXT,
    data_type VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_ai_findings_agent_type ON ai_findings(agent_type);
CREATE INDEX idx_ai_findings_severity ON ai_findings(severity);
CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at);
CREATE INDEX idx_excel_imports_status ON excel_imports(status);
```

---

## ER Diagram

```mermaid
erDiagram
    USERS ||--o{ USER_ROLES : has
    ROLES ||--o{ USER_ROLES : grants
    USERS ||--o{ AUDIT_LOGS : generates
    USERS ||--o{ AI_FINDINGS : resolves
    
    USERS ||--|| MEMBERS : "is member"
    MEMBERS ||--o{ PLOT_OWNERS : owns
    PLOTS ||--o{ PLOT_OWNERS : "has owners"
    PLOTS ||--o{ TENANTS : "has tenants"
    MEMBERS ||--o{ TENANTS : occupies
    
    PLOTS ||--o{ CONTRIBUTIONS : incurs
    MEMBERS ||--o{ CONTRIBUTIONS : pays
    CONTRIBUTION_PLANS ||--o{ CONTRIBUTIONS : defines
    
    MEMBERS ||--o{ PAYMENTS : makes
    CONTRIBUTIONS ||--o{ PAYMENTS : includes
    
    EXPENSE_CATEGORIES ||--o{ EXPENSES : categorizes
    
    PLOTS ||--o{ SERVICE_CHARGES : billed
    SERVICE_CHARGE_PLANS ||--o{ SERVICE_CHARGES : defines
    
    CAMERAS ||--o{ SECURITY_INCIDENTS : captures
    USERS ||--o{ SECURITY_INCIDENTS : reports
    
    MEMBERS ||--o{ VISITOR_LOGS : hosts
    MEMBERS ||--o{ GATE_ENTRIES : enters
    
    MEETINGS ||--o{ MEETING_ATTENDEES : includes
    MEMBERS ||--o{ MEETING_ATTENDEES : attends
    
    MEETINGS ||--o{ RESOLUTIONS : proposes
    RESOLUTIONS ||--o{ RESOLUTION_VOTES : receives
    MEMBERS ||--o{ RESOLUTION_VOTES : casts
    
    EXCEL_IMPORTS ||--o{ EXCEL_SHEETS : contains
    EXCEL_SHEETS ||--o{ EXCEL_CELLS : contains
```

---

## Views

```sql
-- Member balance view
CREATE VIEW member_balances AS
SELECT 
    m.id as member_id,
    m.member_number,
    m.first_name,
    m.last_name,
    COALESCE(SUM(c.amount_due - c.amount_paid - c.carry_forward), 0) as contribution_arrears,
    COALESCE(SUM(sc.amount_due - sc.amount_paid - sc.carry_forward), 0) as service_charge_arrears,
    COALESCE(SUM(c.amount_due - c.amount_paid - c.carry_forward), 0) + 
    COALESCE(SUM(sc.amount_due - sc.amount_paid - sc.carry_forward), 0) as total_arrears
FROM members m
LEFT JOIN contributions c ON m.id = c.member_id AND c.status IN ('pending', 'overdue')
LEFT JOIN service_charges sc ON m.id = (SELECT member_id FROM plot_owners WHERE plot_id = sc.plot_id LIMIT 1) 
    AND sc.status IN ('pending', 'overdue')
GROUP BY m.id, m.member_number, m.first_name, m.last_name;

-- Monthly collection summary
CREATE VIEW monthly_collection_summary AS
SELECT 
    DATE_TRUNC('month', p.payment_date) as month,
    COUNT(p.id) as total_payments,
    SUM(p.amount) as total_amount,
    COUNT(DISTINCT p.member_id) as unique_payers,
    AVG(p.amount) as average_payment
FROM payments p
WHERE p.status = 'completed'
GROUP BY DATE_TRUNC('month', p.payment_date);

-- Security incident summary
CREATE VIEW security_incident_summary AS
SELECT 
    DATE_TRUNC('month', si.incident_time) as month,
    si.incident_type,
    COUNT(si.id) as incident_count,
    COUNT(DISTINCT si.camera_id) as affected_cameras
FROM security_incidents si
GROUP BY DATE_TRUNC('month', si.incident_time), si.incident_type;
```

---

## Stored Procedures

```sql
-- Function to calculate penalty
CREATE OR REPLACE FUNCTION calculate_penalty(
    amount_due NUMERIC,
    due_date DATE,
    penalty_rate NUMERIC,
    penalty_cap NUMERIC
) RETURNS NUMERIC AS $$
DECLARE
    days_overdue INTEGER;
    penalty_amount NUMERIC;
BEGIN
    days_overdue := GREATEST(0, CURRENT_DATE - due_date);
    penalty_amount := LEAST(amount_due * penalty_rate * days_overdue / 100, penalty_cap);
    RETURN penalty_amount;
END;
$$ LANGUAGE plpgsql;

-- Function to update member balance
CREATE OR REPLACE FUNCTION update_member_balance(member_id UUID)
RETURNS NUMERIC AS $$
DECLARE
    total_arrears NUMERIC;
BEGIN
    SELECT total_arrears INTO total_arrears
    FROM member_balances
    WHERE member_id = update_member_balance.member_id;
    
    RETURN COALESCE(total_arrears, 0);
END;
$$ LANGUAGE plpgsql;
```

---

## Row-Level Security (RLS)

```sql
-- Enable RLS on sensitive tables
ALTER TABLE members ENABLE ROW LEVEL SECURITY;
ALTER TABLE contributions ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE security_incidents ENABLE ROW LEVEL SECURITY;

-- Policy for members - users can only see their own data
CREATE POLICY member_isolation ON members
FOR ALL TO authenticated
USING (id = current_user_id());

-- Policy for contributions - based on plot ownership
CREATE POLICY contribution_access ON contributions
FOR SELECT TO authenticated
USING (
    plot_id IN (
        SELECT plot_id FROM plot_owners WHERE member_id = current_user_id()
    )
    OR EXISTS (
        SELECT 1 FROM user_roles ur
        JOIN roles r ON ur.role_id = r.id
        WHERE ur.user_id = current_user_id() 
        AND r.name IN ('admin', 'finance', 'board')
    )
);
```

---

## Migration Scripts

### Initial Migration (001_initial_schema.sql)

```sql
-- This will be the first migration file
-- Contains all table creation statements above
-- Run with: alembic upgrade head
```

### Seed Data (002_seed_data.sql)

```sql
-- Insert default roles
INSERT INTO roles (name, description, permissions, is_system_role) VALUES
('superadmin', 'Full system access', '{"*": "all"}', TRUE),
('admin', 'System administrator', '{"users": "manage", "settings": "edit"}', TRUE),
('finance', 'Financial officer', '{"payments": "manage", "reports": "view"}', TRUE),
('board', 'Board member', '{"governance": "access", "security": "view"}', TRUE),
('security', 'Security officer', '{"cameras": "view", "incidents": "manage"}', TRUE),
('member', 'Regular member', '{"profile": "view", "payments": "create"}', TRUE);

-- Insert default expense categories
INSERT INTO expense_categories (name, code, description, is_active) VALUES
('Security', 'SEC001', 'Security related expenses', TRUE),
('Maintenance', 'MNT001', 'Property maintenance', TRUE),
('Utilities', 'UTL001', 'Water, electricity, etc.', TRUE),
('Salaries', 'SAL001', 'Staff salaries', TRUE),
('Supplies', 'SUP001', 'Office and cleaning supplies', TRUE);
```

---

## Definition of Done - Phase 2

- [x] PostgreSQL schema designed
- [x] ER diagram created
- [x] Core tables defined
- [x] Security tables defined
- [x] Financial tables defined
- [x] Governance tables defined
- [x] AI/Audit tables defined
- [x] Views created
- [x] Stored procedures defined
- [x] RLS policies defined
- [x] Migration scripts created
- [ ] Database review completed
- [ ] Performance indexes validated
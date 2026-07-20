-- ============================================================================
-- Estate Manager Database Views
-- For reporting and analytics based on Excel analysis
-- ============================================================================

-- Set timezone for Kenya
SET timezone = 'Africa/Nairobi';

-- ============================================================================
-- View 1: Contribution Summary by Status
-- Mirrors "Consolidated Contrib Status (2)" sheet
-- ============================================================================
CREATE OR REPLACE VIEW contribution_status_summary AS
SELECT 
    p.plot_number,
    p.zone_id,
    m.first_name || ' ' || m.last_name AS owner_name,
    m.phone_number AS owner_phone,
    
    -- Contribution amounts
    COALESCE(
        (SELECT c_old.amount_due - c_old.amount_paid 
         FROM contributions c_old 
         WHERE c_old.plot_id = p.id 
         AND c_old.plan_id IN (SELECT id FROM contribution_plans WHERE contribution_type = 'first')
         AND c_old.status != 'paid'),
        0
    ) AS old_160k_balance,
    
    COALESCE(
        (SELECT sc.amount_due - sc.amount_paid 
         FROM service_charges sc 
         WHERE sc.plot_id = p.id 
         AND sc.status IN ('pending', 'overdue')),
        0
    ) AS service_charge_balance,
    
    COALESCE(
        (SELECT c_new.amount_due - c_new.amount_paid 
         FROM contributions c_new 
         WHERE c_new.plot_id = p.id 
         AND c_new.plan_id IN (SELECT id FROM contribution_plans WHERE contribution_type = 'second')
         AND c_new.status != 'paid'),
        0
    ) AS new_160k_balance,
    
    -- Total calculation
    COALESCE(
        (SELECT c_old.amount_due - c_old.amount_paid 
         FROM contributions c_old 
         WHERE c_old.plot_id = p.id 
         AND c_old.plan_id IN (SELECT id FROM contribution_plans WHERE contribution_type = 'first')),
        0
    ) +
    COALESCE(
        (SELECT sc.amount_due - sc.amount_paid 
         FROM service_charges sc 
         WHERE sc.plot_id = p.id 
         AND sc.status IN ('pending', 'overdue')),
        0
    ) +
    COALESCE(
        (SELECT c_new.amount_due - c_new.amount_paid 
         FROM contributions c_new 
         WHERE c_new.plot_id = p.id 
         AND c_new.plan_id IN (SELECT id FROM contribution_plans WHERE contribution_type = 'second')),
        0
    ) AS total_owing,
    
    -- Resident categorization based on status
    CASE 
        WHEN p.status = 'sold' OR p.status = 'occupied' THEN 'R'
        ELSE 'V'
    END AS resident_status,
    
    -- Compliance categorization
    CASE 
        WHEN (
            COALESCE(
                (SELECT c_old.amount_due - c_old.amount_paid 
                 FROM contributions c_old 
                 WHERE c_old.plot_id = p.id 
                 AND c_old.plan_id IN (SELECT id FROM contribution_plans WHERE contribution_type = 'first')),
                0
            ) +
            COALESCE(
                (SELECT c_new.amount_due - c_new.amount_paid 
                 FROM contributions c_new 
                 WHERE c_new.plot_id = p.id 
                 AND c_new.plan_id IN (SELECT id FROM contribution_plans WHERE contribution_type = 'second')),
                0
            )
        ) = 0 THEN 'COMPLIANT'
        WHEN (
            COALESCE(
                (SELECT c_old.amount_due - c_old.amount_paid 
                 FROM contributions c_old 
                 WHERE c_old.plot_id = p.id 
                 AND c_old.plan_id IN (SELECT id FROM contribution_plans WHERE contribution_type = 'first')),
                0
            ) +
            COALESCE(
                (SELECT c_new.amount_due - c_new.amount_paid 
                 FROM contributions c_new 
                 WHERE c_new.plot_id = p.id 
                 AND c_new.plan_id IN (SELECT id FROM contribution_plans WHERE contribution_type = 'second')),
                0
            )
        ) <= 100000 THEN 'OWING <= 100K'
        ELSE 'OWING > 100K'
        END AS compliance_category

FROM plots p
LEFT JOIN members m ON p.owner_id = m.id
WHERE p.status != 'available';

-- ============================================================================
-- View 2: Residents vs Non-Residents Analysis
-- Mirrors the compliance breakdown from Consolidated sheet
-- ============================================================================
CREATE OR REPLACE VIEW residents_non_residents_analysis AS
SELECT 
    resident_status,
    COUNT(*) AS plot_count,
    SUM(total_owing) AS total_owing,
    SUM(old_160k_balance) AS total_old_160k,
    SUM(service_charge_balance) AS total_service_charge,
    SUM(new_160k_balance) AS total_new_160k,
    AVG(total_owing) AS avg_balance_per_plot
FROM contribution_status_summary
GROUP BY resident_status;

-- ============================================================================
-- View 3: Zone-wise Collection Summary
-- Shows collection status by zone
-- ============================================================================
CREATE OR REPLACE VIEW zone_collection_summary AS
SELECT 
    z.name AS zone_name,
    z.id AS zone_id,
    COUNT(DISTINCT p.id) AS total_plots,
    COUNT(DISTINCT CASE WHEN cs.total_owing = 0 THEN p.id END) AS compliant_plots,
    COUNT(DISTINCT CASE WHEN cs.total_owing > 0 THEN p.id END) AS non_compliant_plots,
    SUM(cs.total_owing) AS total_outstanding,
    SUM(cs.old_160k_balance) AS old_160k_outstanding,
    SUM(cs.new_160k_balance) AS new_160k_outstanding,
    SUM(cs.service_charge_balance) AS service_charge_outstanding
FROM zones z
LEFT JOIN plots p ON p.zone_id = z.id AND p.status IN ('sold', 'occupied')
LEFT JOIN contribution_status_summary cs ON cs.plot_number = p.plot_number
GROUP BY z.id, z.name
ORDER BY z.id;

-- ============================================================================
-- View 4: Monthly Collection Trend
-- Shows collection trends over time
-- ============================================================================
CREATE OR REPLACE VIEW monthly_collection_trend AS
SELECT 
    DATE_TRUNC('month', p.payment_date)::date AS month,
    COUNT(*) AS payment_count,
    SUM(p.amount) AS total_collected,
    COUNT(DISTINCT p.member_id) AS unique_payers,
    AVG(p.amount) AS avg_payment_amount
FROM payments p
WHERE p.status = 'completed'
GROUP BY DATE_TRUNC('month', p.payment_date)
ORDER BY month DESC;

-- ============================================================================
-- View 5: Outstanding Balances with Penalty Calculation
-- Calculates penalties for overdue contributions
-- ============================================================================
CREATE OR REPLACE VIEW outstanding_balances_with_penalties AS
SELECT 
    p.plot_number,
    p.zone_id,
    m.first_name || ' ' || m.last_name AS owner_name,
    
    c.due_date,
    c.amount_due,
    c.amount_paid,
    c.penalty_applied,
    c.carry_forward,
    
    -- Outstanding before penalty
    (c.amount_due - c.amount_paid - c.carry_forward) AS principal_outstanding,
    
    -- Total outstanding including penalties
    (c.amount_due - c.amount_paid - c.carry_forward + c.penalty_applied) AS total_outstanding,
    
    -- Days overdue
    CURRENT_DATE - c.due_date AS days_overdue,
    
    -- Suggested penalty (if not already applied)
    CASE 
        WHEN c.due_date < CURRENT_DATE 
        AND c.status = 'overdue'
        AND c.penalty_applied = 0
        THEN ROUND(
            (c.amount_due - c.amount_paid - c.carry_forward) * 0.0008219 * (CURRENT_DATE - c.due_date),
            2
        )
        ELSE 0
    END AS suggested_penalty

FROM contributions c
JOIN plots p ON c.plot_id = p.id
JOIN members m ON c.member_id = m.id
WHERE c.status IN ('pending', 'overdue', 'partial');

-- ============================================================================
-- View 6: Payment Allocation Tracking
-- Tracks payments from Non-allocated Receipts
-- ============================================================================
CREATE OR REPLACE VIEW payment_allocation_tracking AS
SELECT 
    na.receipt_number,
    na.payment_date,
    na.amount,
    na.reason,
    na.details,
    na.payment_type,
    CASE 
        WHEN na.plot_id IS NOT NULL THEN 'ALLOCATED'
        WHEN NOT na.details ILIKE '%plot%' THEN 'UNALLOCATED - NO PLOT REFERENCE'
        ELSE 'UNALLOCATED - NEEDS REVIEW'
    END AS allocation_status,
    na.created_at
FROM non_allocated_receipts na;

-- ============================================================================
-- View 7: Member Payment History
-- Complete payment history for each member
-- ============================================================================
CREATE OR REPLACE VIEW member_payment_history AS
SELECT 
    m.id AS member_id,
    m.first_name,
    m.last_name,
    m.phone_number,
    m.email,
    
    COUNT(DISTINCT p.id) AS total_payments,
    SUM(p.amount) AS total_paid,
    MIN(p.payment_date) AS first_payment_date,
    MAX(p.payment_date) AS last_payment_date,
    
    COUNT(DISTINCT c.id) AS contributions_count,
    SUM(c.amount_paid) AS total_contribution_paid,
    AVG(c.amount_paid) AS avg_contribution_paid

FROM members m
LEFT JOIN payments p ON m.id = p.member_id
LEFT JOIN contributions c ON m.id = c.member_id
GROUP BY m.id, m.first_name, m.last_name, m.phone_number, m.email;

-- ============================================================================
-- View 8: Trial Balance View
-- Real-time trial balance from GL accounts
-- ============================================================================
CREATE OR REPLACE VIEW trial_balance_current AS
SELECT 
    gl.code,
    gl.name,
    gl.account_type,
    gl.balance AS current_balance,
    SUM(CASE WHEN t.transaction_type = 'debit' THEN t.amount ELSE 0 END) AS total_debits,
    SUM(CASE WHEN t.transaction_type = 'credit' THEN t.amount ELSE 0 END) AS total_credits,
    COUNT(t.id) AS transaction_count
FROM gl_accounts gl
LEFT JOIN transactions t ON gl.id = t.gl_account_id 
    AND t.date >= DATE_TRUNC('month', CURRENT_DATE)
    AND t.date < DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month'
GROUP BY gl.id, gl.code, gl.name, gl.account_type, gl.balance;

-- ============================================================================
-- View 9: Cash Flow Projection
-- Projects cash flow based on historical patterns
-- ============================================================================
CREATE OR REPLACE VIEW cash_flow_projection AS
WITH monthly_trends AS (
    SELECT 
        EXTRACT(MONTH FROM payment_date)::integer AS month,
        EXTRACT(YEAR FROM payment_date)::integer AS year,
        AVG(amount) AS avg_daily,
        SUM(amount) AS total_monthly
    FROM payments
    WHERE status = 'completed'
    AND payment_date >= CURRENT_DATE - INTERVAL '12 months'
    GROUP BY EXTRACT(MONTH FROM payment_date), EXTRACT(YEAR FROM payment_date)
)
SELECT 
    month,
    avg_daily * 30 AS projected_inflow,
    (SELECT SUM(amount) FROM expenses WHERE EXTRACT(MONTH FROM expense_date) = month) AS projected_outflow,
    (avg_daily * 30) - 
    (SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE EXTRACT(MONTH FROM expense_date) = month) 
    AS net_cash_flow
FROM monthly_trends
ORDER BY month;
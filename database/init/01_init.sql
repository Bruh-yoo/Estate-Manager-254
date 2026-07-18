-- Initial database setup for Estate Manager
-- This script is run on database container initialization

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create default roles
INSERT INTO roles (name, description, permissions, is_system_role) VALUES
('superadmin', 'Full system access', '{"*": "all"}', TRUE),
('admin', 'System administrator', '{"users": "manage", "settings": "edit", "reports": "view"}', TRUE),
('finance', 'Financial officer', '{"payments": "manage", "contributions": "manage", "reports": "view"}', TRUE),
('board', 'Board member', '{"governance": "access", "security": "view", "reports": "view"}', TRUE),
('security', 'Security officer', '{"cameras": "view", "incidents": "manage", "visitors": "manage"}', TRUE),
('member', 'Regular member', '{"profile": "view", "payments": "create"}', TRUE);

-- Create default expense categories
INSERT INTO expense_categories (name, code, description, is_active) VALUES
('Security', 'SEC001', 'Security related expenses', TRUE),
('Maintenance', 'MNT001', 'Property maintenance', TRUE),
('Utilities', 'UTL001', 'Water, electricity, etc.', TRUE),
('Salaries', 'SAL001', 'Staff salaries', TRUE),
('Supplies', 'SUP001', 'Office and cleaning supplies', TRUE);

-- Create default contribution plans
INSERT INTO contribution_plans (name, description, contribution_type, base_amount, is_active) VALUES
('Monthly Contribution', 'Standard monthly contribution for all members', 'monthly', 5000.00, TRUE),
('First Contribution', 'Initial contribution for new members', 'first', 10000.00, TRUE),
('Second Contribution', 'Additional contribution for special projects', 'second', 15000.00, TRUE);
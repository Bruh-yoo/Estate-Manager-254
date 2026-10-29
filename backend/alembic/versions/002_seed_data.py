"""
Seed data migration.

This migration inserts default data for the Estate Manager application:
- System roles (superadmin, admin, finance, board, security, member)
- Expense categories (Security, Maintenance, Utilities, Salaries, Supplies)
- Contribution plans (Monthly, First, Second)

This data is required for the application to function properly.
System roles are marked with is_system_role = TRUE and should not be deleted.
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "002_seed_data"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Insert seed data.
    
    This function inserts:
    1. Default roles with their permissions
    2. Default expense categories
    3. Default contribution plans
    
    All seed data is marked as system data where applicable.
    """
    
    # =========================================================================
    # Insert Default Roles
    # =========================================================================
    
    # System roles define the permission structure for the application
    # Each role has a set of permissions stored as JSON
    bind = op.get_bind()
    bind.exec_driver_sql(
        """
        INSERT INTO roles (name, description, permissions, is_system_role) VALUES
        ('superadmin', 'Full system access', '{"*:all": true, "admin": true, "superadmin": true, "members:read": true, "members:manage": true, "properties:read": true, "properties:manage": true, "contributions:read": true, "contributions:manage": true, "payments:read": true, "payments:manage": true, "finance:read": true, "finance:write": true, "finance:reconcile": true, "ai:findings": true, "ai:write": true, "governance:access": true, "governance:manage": true, "cameras:view": true, "cameras:manage": true, "incidents:view": true, "incidents:manage": true, "visitors:view": true, "visitors:manage": true, "reports:view": true, "profile:view": true, "settings:edit": true}', TRUE),
        ('admin', 'System administrator', '{"admin": true, "members:read": true, "members:manage": true, "properties:read": true, "properties:manage": true, "contributions:read": true, "contributions:manage": true, "payments:read": true, "payments:manage": true, "finance:read": true, "reports:view": true, "settings:edit": true, "governance:access": true, "governance:manage": true, "security:view": true, "profile:view": true}', TRUE),
        ('finance', 'Financial officer', '{"finance:read": true, "finance:write": true, "finance:reconcile": true, "payments:read": true, "payments:manage": true, "contributions:read": true, "contributions:manage": true, "reports:view": true, "profile:view": true}', TRUE),
        ('board', 'Board member', '{"governance:access": true, "governance:manage": true, "security:view": true, "reports:view": true, "members:read": true, "finance:read": true, "profile:view": true}', TRUE),
        ('security', 'Security officer', '{"cameras:view": true, "cameras:manage": true, "incidents:view": true, "incidents:manage": true, "visitors:view": true, "visitors:manage": true, "security:view": true, "profile:view": true}', TRUE),
        ('member', 'Regular member', '{"profile:view": true, "payments:read": true, "contributions:read": true, "properties:read": true}', TRUE)
        """
    )
    
    # =========================================================================
    # Insert Default Expense Categories
    # =========================================================================
    
    # Expense categories are used to classify expenses for reporting
    bind.exec_driver_sql(
        """
        INSERT INTO expense_categories (name, code, description, is_active) VALUES
        ('Security', 'SEC001', 'Security related expenses', TRUE),
        ('Maintenance', 'MNT001', 'Property maintenance', TRUE),
        ('Utilities', 'UTL001', 'Water, electricity, etc.', TRUE),
        ('Salaries', 'SAL001', 'Staff salaries', TRUE),
        ('Supplies', 'SUP001', 'Office and cleaning supplies', TRUE)
        """
    )
    
    # =========================================================================
    # Insert Default Contribution Plans
    # =========================================================================
    
    # Contribution plans define the types of contributions members can make
    # Types: first (initial), second (special), monthly (regular)
    bind.exec_driver_sql(
        """
        INSERT INTO contribution_plans (name, description, contribution_type, base_amount, is_active) VALUES
        ('Monthly Contribution', 'Standard monthly contribution for all members', 'monthly', 5000.00, TRUE),
        ('First Contribution', 'Initial contribution for new members', 'first', 10000.00, TRUE),
        ('Second Contribution', 'Additional contribution for special projects', 'second', 15000.00, TRUE)
        """
    )


def downgrade() -> None:
    """
    Remove seed data.
    
    This function removes all seed data to revert the migration.
    Only system roles and categories are removed.
    """
    
    # Remove seed data
    bind = op.get_bind()
    bind.exec_driver_sql("DELETE FROM roles WHERE is_system_role = TRUE")
    bind.exec_driver_sql("DELETE FROM expense_categories")
    bind.exec_driver_sql("DELETE FROM contribution_plans")
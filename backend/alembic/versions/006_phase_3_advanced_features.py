"""
Phase 3 Database Migration - Advanced AI Agents and Production Features
Alembic migration for all Phase 3 new tables
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic
revision = '006_phase_3_advanced_features'
down_revision = '005_core_domain_services'
branch_labels = None
depends_on = None


def upgrade():
    """Upgrade database for Phase 3"""
    
    # ==================== AI COLLECTIONS TABLES ====================
    op.create_table(
        'ai_collection_strategies',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('member_id', sa.Integer(), nullable=False),
        sa.Column('strategy_type', sa.String(50), nullable=True),
        sa.Column('effectiveness_score', sa.Float(), nullable=True),
        sa.Column('parameters', postgresql.JSON(), nullable=True),
        sa.Column('status', sa.String(20), nullable=True, server_default='active'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['member_id'], ['members.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_ai_collection_member', 'member_id'),
        sa.Index('idx_ai_collection_status', 'status'),
    )
    
    op.create_table(
        'ai_collection_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('strategy_id', sa.Integer(), nullable=True),
        sa.Column('event_type', sa.String(50), nullable=True),
        sa.Column('action_taken', sa.String(500), nullable=True),
        sa.Column('result', sa.String(50), nullable=True),
        sa.Column('details', postgresql.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['strategy_id'], ['ai_collection_strategies.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_ai_collection_event_strategy', 'strategy_id'),
        sa.Index('idx_ai_collection_event_type', 'event_type'),
    )
    
    # ==================== AI COMPLIANCE TABLES ====================
    op.create_table(
        'ai_compliance_violations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('violation_type', sa.String(100), nullable=True),
        sa.Column('severity', sa.String(20), nullable=True),
        sa.Column('description', sa.String(500), nullable=True),
        sa.Column('affected_resources', postgresql.JSON(), nullable=True),
        sa.Column('remediation_plan', postgresql.JSON(), nullable=True),
        sa.Column('resolved_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_ai_compliance_violation_type', 'violation_type'),
        sa.Index('idx_ai_compliance_severity', 'severity'),
    )
    
    op.create_table(
        'ai_compliance_audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('audit_type', sa.String(100), nullable=True),
        sa.Column('findings', postgresql.JSON(), nullable=True),
        sa.Column('status', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_ai_compliance_audit_type', 'audit_type'),
        sa.Index('idx_ai_compliance_audit_created', 'created_at'),
    )
    
    # ==================== AI RISK ASSESSMENT TABLES ====================
    op.create_table(
        'ai_risk_assessments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('risk_category', sa.String(50), nullable=True),
        sa.Column('risk_type', sa.String(100), nullable=True),
        sa.Column('severity_score', sa.Float(), nullable=True),
        sa.Column('probability', sa.Float(), nullable=True),
        sa.Column('impact', sa.Float(), nullable=True),
        sa.Column('mitigation_strategy', postgresql.JSON(), nullable=True),
        sa.Column('owner_id', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(20), nullable=True, server_default='active'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_ai_risk_category', 'risk_category'),
        sa.Index('idx_ai_risk_status', 'status'),
        sa.Index('idx_ai_risk_owner', 'owner_id'),
    )
    
    op.create_table(
        'ai_risk_metrics',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('risk_id', sa.Integer(), nullable=True),
        sa.Column('metric_name', sa.String(100), nullable=True),
        sa.Column('metric_value', sa.Float(), nullable=True),
        sa.Column('trend', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['risk_id'], ['ai_risk_assessments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_ai_risk_metrics_risk', 'risk_id'),
    )
    
    # ==================== AI FORECASTING TABLES ====================
    op.create_table(
        'ai_forecasts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('forecast_type', sa.String(50), nullable=True),
        sa.Column('forecast_period', sa.String(20), nullable=True),
        sa.Column('start_date', sa.DateTime(), nullable=True),
        sa.Column('end_date', sa.DateTime(), nullable=True),
        sa.Column('forecast_data', postgresql.JSON(), nullable=True),
        sa.Column('confidence_level', sa.Float(), nullable=True),
        sa.Column('actual_data', postgresql.JSON(), nullable=True),
        sa.Column('variance', postgresql.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_ai_forecast_type', 'forecast_type'),
        sa.Index('idx_ai_forecast_period', 'forecast_period'),
    )
    
    # ==================== MOBILE APP TABLES ====================
    op.create_table(
        'mobile_devices',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('device_id', sa.String(255), nullable=False, unique=True),
        sa.Column('device_type', sa.String(20), nullable=True),
        sa.Column('os_version', sa.String(50), nullable=True),
        sa.Column('fcm_token', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True, server_default=True),
        sa.Column('last_sync', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_mobile_device_user', 'user_id'),
        sa.Index('idx_mobile_device_id', 'device_id'),
    )
    
    op.create_table(
        'offline_sync_queue',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('device_id', sa.String(255), nullable=True),
        sa.Column('operation_type', sa.String(20), nullable=True),
        sa.Column('endpoint', sa.String(255), nullable=True),
        sa.Column('payload', postgresql.JSON(), nullable=True),
        sa.Column('status', sa.String(20), nullable=True, server_default='pending'),
        sa.Column('retry_count', sa.Integer(), nullable=True, server_default=0),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_sync_queue_user', 'user_id'),
        sa.Index('idx_sync_queue_status', 'status'),
        sa.Index('idx_sync_queue_device', 'device_id'),
    )
    
    # ==================== DASHBOARD TABLES ====================
    op.create_table(
        'dashboards',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(255), nullable=True),
        sa.Column('layout', postgresql.JSON(), nullable=True),
        sa.Column('widgets', postgresql.JSON(), nullable=True),
        sa.Column('is_default', sa.Boolean(), nullable=True, server_default=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_dashboard_user', 'user_id'),
        sa.Index('idx_dashboard_default', 'is_default'),
    )
    
    op.create_table(
        'dashboard_widgets',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('dashboard_id', sa.Integer(), nullable=False),
        sa.Column('widget_type', sa.String(50), nullable=True),
        sa.Column('config', postgresql.JSON(), nullable=True),
        sa.Column('position', postgresql.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['dashboard_id'], ['dashboards.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_dashboard_widget_dashboard', 'dashboard_id'),
        sa.Index('idx_dashboard_widget_type', 'widget_type'),
    )
    
    # ==================== BATCH OPERATIONS TABLES ====================
    op.create_table(
        'batch_jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('job_type', sa.String(50), nullable=True),
        sa.Column('status', sa.String(20), nullable=True, server_default='queued'),
        sa.Column('total_items', sa.Integer(), nullable=True),
        sa.Column('processed_items', sa.Integer(), nullable=True, server_default=0),
        sa.Column('failed_items', sa.Integer(), nullable=True, server_default=0),
        sa.Column('error_log', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_batch_job_type', 'job_type'),
        sa.Index('idx_batch_job_status', 'status'),
        sa.Index('idx_batch_job_created', 'created_at'),
    )
    
    # ==================== NOTIFICATIONS TABLE ====================
    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('type', sa.String(50), nullable=True),
        sa.Column('title', sa.String(255), nullable=True),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('is_read', sa.Boolean(), nullable=True, server_default=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_notification_user', 'user_id'),
        sa.Index('idx_notification_read', 'is_read'),
    )
    
    # ==================== MONITORING TABLES ====================
    op.create_table(
        'system_metrics',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('metric_name', sa.String(255), nullable=True),
        sa.Column('metric_value', sa.Numeric(10, 2), nullable=True),
        sa.Column('timestamp', sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_system_metrics_name', 'metric_name'),
        sa.Index('idx_system_metrics_timestamp', 'timestamp'),
    )
    
    op.create_table(
        'audit_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(50), nullable=True),
        sa.Column('actor_id', sa.Integer(), nullable=True),
        sa.Column('resource_type', sa.String(50), nullable=True),
        sa.Column('resource_id', sa.Integer(), nullable=True),
        sa.Column('action', sa.String(50), nullable=True),
        sa.Column('changes', postgresql.JSON(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['actor_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_audit_event_type', 'event_type'),
        sa.Index('idx_audit_event_actor', 'actor_id'),
        sa.Index('idx_audit_event_resource', ['resource_type', 'resource_id']),
        sa.Index('idx_audit_event_timestamp', 'timestamp'),
    )


def downgrade():
    """Downgrade database from Phase 3"""
    
    # Drop all Phase 3 tables in reverse order
    op.drop_table('audit_events')
    op.drop_table('system_metrics')
    op.drop_table('notifications')
    op.drop_table('batch_jobs')
    op.drop_table('dashboard_widgets')
    op.drop_table('dashboards')
    op.drop_table('offline_sync_queue')
    op.drop_table('mobile_devices')
    op.drop_table('ai_forecasts')
    op.drop_table('ai_risk_metrics')
    op.drop_table('ai_risk_assessments')
    op.drop_table('ai_compliance_audit_logs')
    op.drop_table('ai_compliance_violations')
    op.drop_table('ai_collection_events')
    op.drop_table('ai_collection_strategies')

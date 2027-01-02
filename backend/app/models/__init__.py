"""Models module - exports all database models."""

from app.models.ai import AIConversation, AIFinding, AIMessage, AIModel, AIUsageLog
from app.models.audit import AuditChainHead, AuditLog, ExcelCell, ExcelImport, ExcelSheet
from app.models.estate import Estate
from app.models.finance import (
    Contribution,
    ContributionPlan,
    Expense,
    ExpenseCategory,
    MPESTATransaction,
    Payment,
    ServiceCharge,
    ServiceChargePlan,
)
from app.models.governance import BoardRole, Meeting, MeetingAttendee, Resolution, ResolutionVote
from app.models.maintenance import MaintenanceAsset, MaintenanceRequest, MaintenanceWorkOrder
from app.models.member import Member
from app.models.property import Plot, PlotOwner, Tenant
from app.models.security import Camera, GateEntry, PatrolLog, SecurityIncident
from app.models.user import Role, User, UserRole
from app.models.visitor import VisitorLog

__all__ = [
    "Estate",
    # User models
    "User",
    "Role",
    "UserRole",
    # Member models
    "Member",
    # Property models
    "Plot",
    "PlotOwner",
    "Tenant",
    # Finance models
    "ContributionPlan",
    "Contribution",
    "Payment",
    "MPESTATransaction",
    "ServiceChargePlan",
    "ServiceCharge",
    "ExpenseCategory",
    "Expense",
    # Security models
    "Camera",
    "SecurityIncident",
    "GateEntry",
    "PatrolLog",
    # Visitor models
    "VisitorLog",
    # Governance models
    "Meeting",
    "MeetingAttendee",
    "Resolution",
    "ResolutionVote",
    "BoardRole",
    # Audit models
    "AuditLog",
    "ExcelImport",
    "ExcelSheet",
    "ExcelCell",
    # AI models
    "AIFinding",
    "AIConversation",
    "AIMessage",
    "AIModel",
    "AIUsageLog",
    # Maintenance models
    "MaintenanceRequest",
    "MaintenanceWorkOrder",
    "MaintenanceAsset",
    # AuditChainHead model
    "AuditChainHead",
]

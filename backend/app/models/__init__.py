"""Models module - exports all database models."""

from app.models.estate import Estate
from app.models.user import User, Role, UserRole
from app.models.member import Member
from app.models.property import Plot, PlotOwner, Tenant
from app.models.finance import (
    ContributionPlan,
    Contribution,
    Payment,
    MPESTATransaction,
    ServiceChargePlan,
    ServiceCharge,
    ExpenseCategory,
    Expense,
)
from app.models.security import Camera, SecurityIncident, GateEntry, PatrolLog
from app.models.visitor import VisitorLog
from app.models.governance import Meeting, MeetingAttendee, Resolution, ResolutionVote, BoardRole
from app.models.audit import AuditLog, ExcelImport, ExcelSheet, ExcelCell
from app.models.maintenance import MaintenanceRequest, MaintenanceWorkOrder, MaintenanceAsset
from app.models.ai import AIFinding, AIConversation, AIMessage, AIModel, AIUsageLog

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
]

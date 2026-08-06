"""AI and audit models."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import String, DateTime, Boolean, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AIFinding(Base):
    """AI finding model."""

    __tablename__ = "ai_findings"

    id: Mapped[int] = mapped_column(primary_key=True)
    agent_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # data_quality, audit, risk, etc.
    severity: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # info, warning, critical
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1000))
    entity_type: Mapped[Optional[str]] = mapped_column(String(50))
    entity_id: Mapped[Optional[str]] = mapped_column(String(100))
    recommendation: Mapped[Optional[str]] = mapped_column(String(1000))
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    resolved_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<AIFinding {self.title}:{self.severity}>"


class AuditLog(Base):
    """Audit log model."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id")
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[Optional[str]] = mapped_column(String(50))
    resource_id: Mapped[Optional[str]] = mapped_column(String(100))
    old_values: Mapped[Optional[dict]] = mapped_column(JSON)
    new_values: Mapped[Optional[dict]] = mapped_column(JSON)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45))
    user_agent: Mapped[Optional[str]] = mapped_column(String(500))
    session_id: Mapped[Optional[str]] = mapped_column(String(100))
    request_id: Mapped[Optional[str]] = mapped_column(String(100))
    correlation_id: Mapped[Optional[str]] = mapped_column(String(100))
    risk_score: Mapped[float] = mapped_column(default=0.0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.action}:{self.created_at}>"


class ExcelImport(Base):
    """Excel import model."""

    __tablename__ = "excel_imports"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[Optional[int]] = mapped_column()
    sheet_count: Mapped[Optional[int]] = mapped_column()
    row_count: Mapped[Optional[int]] = mapped_column()
    status: Mapped[str] = mapped_column(
        String(20), default="processing"
    )  # processing, completed, failed
    error_message: Mapped[Optional[str]] = mapped_column(String(500))
    imported_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id")
    )
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    sheets: Mapped[list["ExcelSheet"]] = relationship(
        back_populates="excel_import", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<ExcelImport {self.original_filename}:{self.status}>"


class ExcelSheet(Base):
    """Excel sheet model."""

    __tablename__ = "excel_sheets"

    id: Mapped[int] = mapped_column(primary_key=True)
    import_id: Mapped[int] = mapped_column(
        ForeignKey("excel_imports.id", ondelete="CASCADE")
    )
    sheet_name: Mapped[str] = mapped_column(String(255), nullable=False)
    sheet_index: Mapped[Optional[int]] = mapped_column()
    row_count: Mapped[Optional[int]] = mapped_column()
    column_count: Mapped[Optional[int]] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    excel_import: Mapped["ExcelImport"] = relationship(
        back_populates="sheets", lazy="selectin"
    )
    cells: Mapped[list["ExcelCell"]] = relationship(
        back_populates="sheet", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<ExcelSheet {self.sheet_name}>"


class ExcelCell(Base):
    """Excel cell model."""

    __tablename__ = "excel_cells"

    id: Mapped[int] = mapped_column(primary_key=True)
    sheet_id: Mapped[int] = mapped_column(
        ForeignKey("excel_sheets.id", ondelete="CASCADE")
    )
    row_number: Mapped[Optional[int]] = mapped_column()
    column_number: Mapped[Optional[int]] = mapped_column()
    cell_address: Mapped[Optional[str]] = mapped_column(String(10))
    value: Mapped[Optional[str]] = mapped_column(String(1000))
    formula: Mapped[Optional[str]] = mapped_column(String(500))
    data_type: Mapped[Optional[str]] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    sheet: Mapped["ExcelSheet"] = relationship(
        back_populates="cells", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<ExcelCell {self.cell_address}>"

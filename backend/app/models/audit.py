"""AI and audit models."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AuditLog(Base):
    """Audit log model."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    estate_id: Mapped[int | None] = mapped_column(
        ForeignKey("estates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(50))
    resource_id: Mapped[str | None] = mapped_column(String(100))
    old_values: Mapped[dict | None] = mapped_column(JSON)
    new_values: Mapped[dict | None] = mapped_column(JSON)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(String(500))
    session_id: Mapped[str | None] = mapped_column(String(100))
    request_id: Mapped[str | None] = mapped_column(String(100))
    correlation_id: Mapped[str | None] = mapped_column(String(100))
    risk_score: Mapped[float] = mapped_column(default=0.0)
    previous_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    entry_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    hash_version: Mapped[int | None] = mapped_column(nullable=True, index=True)
    chain_scope: Mapped[str | None] = mapped_column(String(64), nullable=True)
    chain_scope_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return f"<AuditLog {self.action}:{self.created_at}>"


class AuditChainHead(Base):
    """Current hash head for one estate or the global audit chain."""

    __tablename__ = "audit_chain_heads"

    chain_scope: Mapped[str] = mapped_column(String(64), primary_key=True)
    chain_scope_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    latest_entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    latest_audit_id: Mapped[int | None] = mapped_column(BigInteger(), nullable=True)
    hash_version: Mapped[int] = mapped_column(default=2, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ExcelImport(Base):
    """Excel import model."""

    __tablename__ = "excel_imports"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int | None] = mapped_column()
    sheet_count: Mapped[int | None] = mapped_column()
    row_count: Mapped[int | None] = mapped_column()
    status: Mapped[str] = mapped_column(
        String(20), default="processing"
    )  # processing, completed, failed
    error_message: Mapped[str | None] = mapped_column(String(500))
    imported_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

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
    import_id: Mapped[int] = mapped_column(ForeignKey("excel_imports.id", ondelete="CASCADE"))
    sheet_name: Mapped[str] = mapped_column(String(255), nullable=False)
    sheet_index: Mapped[int | None] = mapped_column()
    row_count: Mapped[int | None] = mapped_column()
    column_count: Mapped[int | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    excel_import: Mapped["ExcelImport"] = relationship(back_populates="sheets", lazy="selectin")
    cells: Mapped[list["ExcelCell"]] = relationship(back_populates="sheet", lazy="selectin")

    def __repr__(self) -> str:
        return f"<ExcelSheet {self.sheet_name}>"


class ExcelCell(Base):
    """Excel cell model."""

    __tablename__ = "excel_cells"

    id: Mapped[int] = mapped_column(primary_key=True)
    sheet_id: Mapped[int] = mapped_column(ForeignKey("excel_sheets.id", ondelete="CASCADE"))
    row_number: Mapped[int | None] = mapped_column()
    column_number: Mapped[int | None] = mapped_column()
    cell_address: Mapped[str | None] = mapped_column(String(10))
    value: Mapped[str | None] = mapped_column(String(1000))
    formula: Mapped[str | None] = mapped_column(String(500))
    data_type: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    sheet: Mapped["ExcelSheet"] = relationship(back_populates="cells", lazy="selectin")

    def __repr__(self) -> str:
        return f"<ExcelCell {self.cell_address}>"

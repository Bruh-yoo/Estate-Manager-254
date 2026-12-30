from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class VisitorSafeResponse(BaseModel):
    """Visitor response that never exposes identity-document numbers."""

    id: int
    visitor_name: str
    visitor_phone: str | None = None
    purpose: str
    host_member_id: UUID
    expected_check_in: datetime
    expected_check_out: datetime | None = None
    status: str
    registered_by: UUID | None = None
    registered_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

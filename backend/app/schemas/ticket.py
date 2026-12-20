import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TicketPriority, TicketStatus
from app.schemas.category import CategoryRead
from app.schemas.user import UserBrief


class TicketCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10_000)
    category_id: uuid.UUID
    priority: TicketPriority = TicketPriority.MEDIUM
    assigned_agent_id: uuid.UUID | None = None


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1, max_length=10_000)
    priority: TicketPriority | None = None
    category_id: uuid.UUID | None = None
    clear_ai_suggestions: bool = False


class TicketStatusUpdate(BaseModel):
    status: TicketStatus
    note: str | None = Field(default=None, max_length=500)


class TicketAssignment(BaseModel):
    assigned_agent_id: uuid.UUID | None = None


class StatusHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    from_status: TicketStatus | None = None
    to_status: TicketStatus | None = None
    note: str | None = None
    created_at: datetime


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ticket_number: str
    title: str
    description: str
    status: TicketStatus
    priority: TicketPriority
    category: CategoryRead
    reporter: UserBrief
    assigned_agent: UserBrief | None = None
    sla_due_at: datetime | None = None
    is_overdue: bool = False
    comment_count: int = 0
    first_response_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None = None
    closed_at: datetime | None = None
    ai_category_suggestion: str | None = None
    ai_priority_suggestion: str | None = None
    status_history: list[StatusHistoryRead] = []

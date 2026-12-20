import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Sequence,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import TicketPriority, TicketStatus, _enum_values

# Sequence for human-friendly ticket numbers (TMS-000001, ...)
ticket_number_seq = Sequence("ticket_number_seq", metadata=Base.metadata, start=1)

# SLA hours by priority (docs/02 §6)
SLA_HOURS: dict[TicketPriority, int] = {
    TicketPriority.URGENT: 4,
    TicketPriority.HIGH: 8,
    TicketPriority.MEDIUM: 24,
    TicketPriority.LOW: 72,
}


class Ticket(TimestampMixin, Base):
    __tablename__ = "tickets"
    __table_args__ = (
        Index("idx_tickets_status", "status"),
        Index("idx_tickets_priority", "priority"),
        Index("idx_tickets_assigned_agent", "assigned_agent_id"),
        Index("idx_tickets_reporter", "reporter_id"),
        Index("idx_tickets_category", "category_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    ticket_number: Mapped[str] = mapped_column(String(20), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[TicketStatus] = mapped_column(
        Enum(TicketStatus, name="ticket_status", native_enum=True, values_callable=_enum_values),
        default=TicketStatus.OPEN,
        index=True,
    )
    priority: Mapped[TicketPriority] = mapped_column(
        Enum(
            TicketPriority, name="ticket_priority", native_enum=True, values_callable=_enum_values
        ),
        default=TicketPriority.MEDIUM,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("categories.id"))
    reporter_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    assigned_agent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))

    sla_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    first_response_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Phase 3 AI placeholders (not used yet)
    ai_category_suggestion: Mapped[str | None] = mapped_column(String(80))
    ai_priority_suggestion: Mapped[str | None] = mapped_column(String(20))

    category = relationship("Category", back_populates="tickets", lazy="joined")
    reporter = relationship(
        "User", back_populates="reported_tickets", foreign_keys=[reporter_id], lazy="joined"
    )
    assigned_agent = relationship(
        "User", back_populates="assigned_tickets", foreign_keys=[assigned_agent_id], lazy="joined"
    )
    comments = relationship(
        "Comment", back_populates="ticket", cascade="all, delete-orphan", lazy="selectin"
    )
    status_history = relationship(
        "TicketStatusHistory",
        back_populates="ticket",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="TicketStatusHistory.created_at",
    )

    @property
    def is_overdue(self) -> bool:
        if self.sla_due_at is None:
            return False
        if self.status in (TicketStatus.RESOLVED, TicketStatus.CLOSED):
            return False
        now = datetime.now(self.sla_due_at.tzinfo)
        return now > self.sla_due_at

"""Ticket business logic: workflow state machine, SLA, assignment, numbering."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DomainError, InvalidStateTransition, NotAllowed, NotFound
from app.models import (
    SLA_HOURS,
    Category,
    Ticket,
    TicketPriority,
    TicketStatus,
    TicketStatusHistory,
    User,
    UserRole,
)
from app.services.notification import notify, notify_ticket_event

# ---------------------------------------------------------------------------
# Workflow state machine (docs/02 §5)
# ---------------------------------------------------------------------------

VALID_TRANSITIONS: dict[TicketStatus, set[TicketStatus]] = {
    TicketStatus.OPEN: {TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED},
    TicketStatus.IN_PROGRESS: {TicketStatus.RESOLVED, TicketStatus.OPEN},
    TicketStatus.RESOLVED: {TicketStatus.CLOSED, TicketStatus.IN_PROGRESS},
    TicketStatus.CLOSED: {TicketStatus.OPEN},
}


def validate_transition(from_status: TicketStatus, to_status: TicketStatus) -> None:
    if to_status not in VALID_TRANSITIONS.get(from_status, set()):
        raise InvalidStateTransition(
            f"Invalid status transition from '{from_status.value}' to '{to_status.value}'"
        )


def check_status_permission(user: User, ticket: Ticket, target: TicketStatus) -> None:
    """RBAC gate on top of the state machine. Raises InvalidStateTransition / NotAllowed."""
    validate_transition(ticket.status, target)

    if user.role == UserRole.ADMIN:
        return

    if user.role == UserRole.CUSTOMER:
        if ticket.reporter_id != user.id:
            raise NotAllowed("Customers can only change their own tickets")
        # customer: close resolved ticket, or reopen closed ticket
        if target == TicketStatus.CLOSED and ticket.status == TicketStatus.RESOLVED:
            return
        if target == TicketStatus.OPEN and ticket.status == TicketStatus.CLOSED:
            return
        raise NotAllowed(f"Customers cannot move a ticket to '{target.value}'")

    # agent
    if ticket.assigned_agent_id not in (None, user.id):
        raise NotAllowed("Ticket is assigned to another agent")
    if ticket.status == TicketStatus.CLOSED:
        raise NotAllowed("Closed tickets cannot be changed by agents")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def next_ticket_number(session: AsyncSession) -> str:
    result = await session.execute(text("SELECT nextval('ticket_number_seq')"))
    n = result.scalar_one()
    return f"TMS-{n:06d}"


def compute_sla_due(priority: TicketPriority, created_at: datetime | None = None) -> datetime:
    base = created_at or datetime.now(UTC)
    return base + timedelta(hours=SLA_HOURS[priority])


def assert_can_view(user: User, ticket: Ticket) -> None:
    if user.role in (UserRole.ADMIN, UserRole.AGENT):
        return
    if ticket.reporter_id == user.id:
        return
    # 404 not 403: enumeration safety
    raise NotFound("Ticket not found")


def assert_can_mutate(user: User, ticket: Ticket) -> None:
    if user.role == UserRole.ADMIN:
        return
    if user.role == UserRole.AGENT:
        if ticket.assigned_agent_id in (None, user.id):
            return
        raise NotAllowed("Ticket is assigned to another agent")
    raise NotAllowed("Reporters cannot mutate tickets directly")


# ---------------------------------------------------------------------------
# Operations
# ---------------------------------------------------------------------------


def _validate_assignee(user: User, agent_id: uuid.UUID) -> None:
    """Shared assignment rules (used at creation and via PATCH assignment)."""
    if user.role == UserRole.CUSTOMER:
        raise NotAllowed("Customers cannot assign tickets")
    if user.role == UserRole.AGENT and agent_id != user.id:
        raise NotAllowed("Agents can only assign tickets to themselves")


async def _fetch_valid_assignee(session: AsyncSession, agent_id: uuid.UUID) -> User:
    target = await session.get(User, agent_id)
    if target is None:
        raise NotFound("User not found")
    if target.role not in (UserRole.AGENT, UserRole.ADMIN):
        raise DomainError("Assignee must be an agent or admin")
    if not target.is_active:
        raise DomainError("Assignee account is disabled")
    return target


async def create_ticket(
    session: AsyncSession,
    reporter: User,
    title: str,
    description: str,
    category_id: uuid.UUID,
    priority: TicketPriority,
    assigned_agent_id: uuid.UUID | None = None,
) -> Ticket:
    category = await session.get(Category, category_id)
    if category is None or not category.is_active:
        raise NotFound("Category not found")

    if assigned_agent_id is not None:
        _validate_assignee(reporter, assigned_agent_id)
        await _fetch_valid_assignee(session, assigned_agent_id)

    ticket = Ticket(
        ticket_number=await next_ticket_number(session),
        title=title,
        description=description,
        priority=priority,
        status=TicketStatus.OPEN,
        category_id=category_id,
        reporter_id=reporter.id,
        assigned_agent_id=assigned_agent_id,
        sla_due_at=compute_sla_due(priority),
    )
    session.add(ticket)
    await session.flush()  # get ticket.id

    session.add(
        TicketStatusHistory(
            ticket_id=ticket.id,
            changed_by=reporter.id,
            from_status=None,
            to_status=TicketStatus.OPEN,
            note="Ticket created",
        )
    )
    if assigned_agent_id is not None:
        session.add(
            TicketStatusHistory(
                ticket_id=ticket.id,
                changed_by=reporter.id,
                to_assignee=assigned_agent_id,
                note="Assigned at creation",
            )
        )
        if assigned_agent_id != reporter.id:
            await notify(
                session,
                assigned_agent_id,
                "ticket_assigned",
                f"You were assigned {ticket.ticket_number}",
                ticket.title,
                ticket.id,
            )
    await session.commit()
    await session.refresh(ticket)
    return ticket


async def change_status(
    session: AsyncSession,
    user: User,
    ticket: Ticket,
    target: TicketStatus,
    note: str | None = None,
) -> Ticket:
    check_status_permission(user, ticket, target)

    # auto-claim: agent moving OPEN -> IN_PROGRESS on unassigned ticket claims it
    if (
        user.role == UserRole.AGENT
        and target == TicketStatus.IN_PROGRESS
        and ticket.assigned_agent_id is None
    ):
        ticket.assigned_agent_id = user.id

    from_status = ticket.status
    ticket.status = target
    if target == TicketStatus.RESOLVED and ticket.resolved_at is None:
        ticket.resolved_at = datetime.now(UTC)
    if target == TicketStatus.CLOSED:
        ticket.closed_at = datetime.now(UTC)
        ticket.resolved_at = ticket.resolved_at or datetime.now(UTC)
    if target == TicketStatus.IN_PROGRESS and from_status == TicketStatus.CLOSED:
        ticket.closed_at = None

    session.add(
        TicketStatusHistory(
            ticket_id=ticket.id,
            changed_by=user.id,
            from_status=from_status,
            to_status=target,
            note=note,
        )
    )
    await notify_ticket_event(
        session,
        ticket,
        "status_changed",
        f"{ticket.ticket_number} moved to {target.value.replace('_', ' ')}",
        f"Status changed by {user.full_name}.",
        exclude_user_ids={user.id},
    )
    await session.commit()
    await session.refresh(ticket)
    return ticket


async def assign_ticket(
    session: AsyncSession, user: User, ticket: Ticket, agent_id: uuid.UUID | None
) -> Ticket:
    if user.role == UserRole.CUSTOMER:
        raise NotAllowed("Customers cannot assign tickets")
    if user.role == UserRole.AGENT:
        # agents may only assign to themselves (self-claim) or unassign their own ticket
        if agent_id is not None and agent_id != user.id:
            raise NotAllowed("Agents can only assign tickets to themselves")
        if agent_id is None and ticket.assigned_agent_id not in (None, user.id):
            raise NotAllowed("Ticket is assigned to another agent")

    previous = ticket.assigned_agent_id

    if agent_id is None:
        ticket.assigned_agent_id = None
    else:
        await _fetch_valid_assignee(session, agent_id)
        ticket.assigned_agent_id = agent_id

    if ticket.assigned_agent_id != previous:
        session.add(
            TicketStatusHistory(
                ticket_id=ticket.id,
                changed_by=user.id,
                from_assignee=previous,
                to_assignee=ticket.assigned_agent_id,
                note="Assignment changed",
            )
        )
        if ticket.assigned_agent_id is not None:
            await notify(
                session,
                ticket.assigned_agent_id,
                "ticket_assigned",
                f"You were assigned {ticket.ticket_number}",
                ticket.title,
                ticket.id,
            )
    await session.commit()
    await session.refresh(ticket)
    return ticket

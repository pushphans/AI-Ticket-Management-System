"""Notification service: create notifications for ticket events.

Called from ticket/comment services within the same transaction.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Notification


async def notify(
    session: AsyncSession,
    user_id: uuid.UUID,
    type_: str,
    title: str,
    body: str = "",
    ticket_id: uuid.UUID | None = None,
) -> None:
    session.add(
        Notification(user_id=user_id, type=type_, title=title, body=body, ticket_id=ticket_id)
    )


async def notify_ticket_event(
    session: AsyncSession,
    ticket,
    type_: str,
    title: str,
    body: str = "",
    exclude_user_ids: set[uuid.UUID] | None = None,
) -> None:
    """Notify reporter + assignee (excluding excluded users, e.g. the actor)."""
    exclude = exclude_user_ids or set()
    recipients: set[uuid.UUID] = set()
    if ticket.reporter_id:
        recipients.add(ticket.reporter_id)
    if ticket.assigned_agent_id:
        recipients.add(ticket.assigned_agent_id)
    for user_id in recipients - exclude:
        await notify(session, user_id, type_, title, body, ticket.id)

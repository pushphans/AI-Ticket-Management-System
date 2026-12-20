"""Comment business logic: access scoping, internal notes, reopen-on-comment, first response."""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DomainError, NotAllowed, NotFound
from app.models import Comment, Ticket, TicketStatus, User, UserRole

COMMENT_EDIT_WINDOW_MINUTES = 15


def assert_can_comment(user: User, ticket: Ticket) -> None:
    if user.role == UserRole.ADMIN:
        return
    if user.role == UserRole.AGENT:
        return  # agents may comment anywhere (view-all policy)
    if ticket.reporter_id == user.id:
        return
    raise NotFound("Ticket not found")


async def add_comment(
    session: AsyncSession, user: User, ticket: Ticket, body: str, is_internal: bool
) -> Comment:
    assert_can_comment(user, ticket)

    if is_internal and user.role == UserRole.CUSTOMER:
        raise DomainError("Only agents and admins can post internal notes")

    # closed ticket: customer comment reopens it; agent/admin cannot comment on closed
    if ticket.status == TicketStatus.CLOSED:
        if user.role == UserRole.CUSTOMER and ticket.reporter_id == user.id:
            from app.services.ticket import change_status

            await change_status(
                session, user, ticket, TicketStatus.OPEN, note="Reopened by customer comment"
            )
            # refresh after the status change committed
            ticket = await session.get(Ticket, ticket.id)
        else:
            raise DomainError("Closed tickets are read-only for staff")

    comment = Comment(ticket_id=ticket.id, author_id=user.id, body=body, is_internal=is_internal)
    session.add(comment)

    # first public agent reply sets first_response_at
    if (
        not is_internal
        and user.role in (UserRole.AGENT, UserRole.ADMIN)
        and ticket.first_response_at is None
    ):
        ticket.first_response_at = datetime.now(UTC)

    # notify the other party about new comments.
    # Internal notes notify only other staff (the assignee) — never the reporter.
    from app.services.notification import notify, notify_ticket_event

    if is_internal:
        if ticket.assigned_agent_id and ticket.assigned_agent_id != user.id:
            await notify(
                session,
                ticket.assigned_agent_id,
                "new_comment",
                f"Internal note on {ticket.ticket_number}",
                body[:200],
                ticket.id,
            )
    else:
        await notify_ticket_event(
            session,
            ticket,
            "new_comment",
            f"New comment on {ticket.ticket_number}",
            body[:200],
            exclude_user_ids={user.id},
        )

    await session.commit()
    await session.refresh(comment)
    return comment


async def edit_comment(session: AsyncSession, user: User, comment: Comment, body: str) -> Comment:
    if comment.author_id != user.id and user.role != UserRole.ADMIN:
        raise NotAllowed("You can only edit your own comments")
    age = datetime.now(UTC) - comment.updated_at
    if age.total_seconds() > COMMENT_EDIT_WINDOW_MINUTES * 60 and user.role != UserRole.ADMIN:
        raise DomainError(
            f"Comments can only be edited within {COMMENT_EDIT_WINDOW_MINUTES} minutes"
        )
    comment.body = body
    await session.commit()
    await session.refresh(comment)
    return comment


async def delete_comment(session: AsyncSession, user: User, comment: Comment) -> None:
    if comment.author_id != user.id and user.role != UserRole.ADMIN:
        raise NotAllowed("You can only delete your own comments")
    await session.delete(comment)
    await session.commit()

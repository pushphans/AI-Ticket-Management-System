"""AI endpoints: on-demand summarize + draft reply (assigned agent / admin only)."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_staff
from app.core.exceptions import NotAllowed, NotFound
from app.db.session import get_db
from app.models import Ticket, User, UserRole
from app.schemas.ai import DraftReplyResponse, SummarizeResponse
from app.services.ai import get_provider

router = APIRouter(prefix="/tickets/{ticket_id}/ai", tags=["ai"])


async def _get_ticket_for_ai(ticket_id: uuid.UUID, user: User, db: AsyncSession) -> Ticket:
    ticket = await db.get(Ticket, ticket_id)
    if ticket is None:
        raise NotFound("Ticket not found")
    if user.role == UserRole.CUSTOMER:
        raise NotFound("Ticket not found")
    if user.role == UserRole.AGENT and ticket.assigned_agent_id != user.id:
        raise NotAllowed("Only the assigned agent or an admin can use AI features here")
    return ticket


def _ticket_info(ticket: Ticket) -> dict:
    return {
        "ticket_number": ticket.ticket_number,
        "title": ticket.title,
        "description": ticket.description,
        "status": ticket.status.value,
        "priority": ticket.priority.value,
        "category": ticket.category.name if ticket.category else "Other",
        "reporter": ticket.reporter.full_name if ticket.reporter else "unknown",
        "assigned_agent": ticket.assigned_agent.full_name if ticket.assigned_agent else None,
    }


def _comments_info(ticket: Ticket) -> list[dict]:
    return [
        {
            "author": c.author.full_name if c.author else "unknown",
            "body": c.body,
            "is_internal": c.is_internal,
        }
        for c in sorted(ticket.comments, key=lambda c: c.created_at)
    ]


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize(
    ticket_id: uuid.UUID,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    ticket = await _get_ticket_for_ai(ticket_id, user, db)
    provider = get_provider()
    summary = provider.summarize(_ticket_info(ticket), _comments_info(ticket))
    return SummarizeResponse(summary=summary)


@router.post("/draft-reply", response_model=DraftReplyResponse)
async def draft_reply(
    ticket_id: uuid.UUID,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    ticket = await _get_ticket_for_ai(ticket_id, user, db)
    provider = get_provider()
    draft = provider.draft_reply(_ticket_info(ticket), _comments_info(ticket))
    return DraftReplyResponse(draft=draft)

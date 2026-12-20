"""Background tasks for AI features (run after ticket creation)."""

import uuid

from sqlalchemy import select

from app.models import Category, Ticket
from app.services.ai import get_provider


async def classify_ticket_background(ticket_id: uuid.UUID) -> None:
    """Classify a freshly created ticket and store suggestions.

    Never raises: a failed classification must not break ticket creation.
    """
    try:
        # imported at call time so tests can redirect it to the test DB
        from app.db.session import async_session_maker

        async with async_session_maker() as session:
            ticket = await session.get(Ticket, ticket_id)
            if ticket is None:
                return
            categories = [c.name for c in (await session.execute(select(Category))).scalars()]
            provider = get_provider()
            result = provider.classify(ticket.title, ticket.description, categories)
            ticket.ai_category_suggestion = result.category
            ticket.ai_priority_suggestion = result.priority
            await session.commit()
    except Exception:
        import logging

        logging.getLogger("tms.ai").exception("Background classification failed")

"""Dashboard analytics endpoints (docs/04 §8)."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_admin, require_roles
from app.db.session import get_db
from app.models import (
    Category,
    Ticket,
    TicketPriority,
    TicketStatus,
    User,
    UserRole,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

ACTIVE_STATUSES = (TicketStatus.OPEN, TicketStatus.IN_PROGRESS)


async def _count_by(session: AsyncSession, column, base_filter=None) -> dict[str, int]:
    query = select(column, func.count()).select_from(Ticket).group_by(column)
    if base_filter is not None:
        query = query.where(base_filter)
    rows = (await session.execute(query)).all()
    return {str(k.value if hasattr(k, "value") else k): v for k, v in rows}


@router.get("/admin")
async def admin_dashboard(
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    total = (await db.execute(select(func.count()).select_from(Ticket))).scalar_one()

    by_status = await _count_by(db, Ticket.status)
    by_priority = await _count_by(db, Ticket.priority)

    # by category
    cat_rows = (
        await db.execute(
            select(Category.name, func.count(Ticket.id))
            .join(Ticket, Ticket.category_id == Category.id)
            .group_by(Category.name)
        )
    ).all()
    by_category = [{"name": name, "count": cnt} for name, cnt in cat_rows]

    # agent workload: open+in-progress per agent
    workload_rows = (
        await db.execute(
            select(User.full_name, func.count(Ticket.id))
            .join(Ticket, Ticket.assigned_agent_id == User.id)
            .where(Ticket.status.in_(ACTIVE_STATUSES))
            .group_by(User.full_name)
            .order_by(func.count(Ticket.id).desc())
        )
    ).all()
    agent_workload = [{"name": name, "count": cnt} for name, cnt in workload_rows]

    unassigned = (
        await db.execute(
            select(func.count())
            .select_from(Ticket)
            .where(Ticket.assigned_agent_id.is_(None), Ticket.status.in_(ACTIVE_STATUSES))
        )
    ).scalar_one()

    return {
        "totals": {"all": total, "unassigned_active": unassigned},
        "by_status": {s.value: by_status.get(s.value, 0) for s in TicketStatus},
        "by_priority": {p.value: by_priority.get(p.value, 0) for p in TicketPriority},
        "by_category": by_category,
        "agent_workload": agent_workload,
    }


@router.get("/agent")
async def agent_dashboard(
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.AGENT)),
    db: AsyncSession = Depends(get_db),
):
    assigned_open = (
        await db.execute(
            select(func.count())
            .select_from(Ticket)
            .where(
                Ticket.assigned_agent_id == user.id,
                Ticket.status.in_(ACTIVE_STATUSES),
            )
        )
    ).scalar_one()

    unassigned_open = (
        await db.execute(
            select(func.count())
            .select_from(Ticket)
            .where(
                Ticket.assigned_agent_id.is_(None),
                Ticket.status.in_(ACTIVE_STATUSES),
            )
        )
    ).scalar_one()

    resolved_total = (
        await db.execute(
            select(func.count())
            .select_from(Ticket)
            .where(
                Ticket.assigned_agent_id == user.id,
                Ticket.status.in_([TicketStatus.RESOLVED, TicketStatus.CLOSED]),
            )
        )
    ).scalar_one()

    return {
        "assigned_open": assigned_open,
        "unassigned_open": unassigned_open,
        "resolved_total": resolved_total,
    }


@router.get("/customer")
async def customer_dashboard(
    user: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: AsyncSession = Depends(get_db),
):
    by_status = await _count_by(db, Ticket.status, Ticket.reporter_id == user.id)
    return {
        "by_status": {s.value: by_status.get(s.value, 0) for s in TicketStatus},
        "total": sum(by_status.values()),
    }

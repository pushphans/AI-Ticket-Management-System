import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_staff
from app.core.exceptions import DomainError, NotAllowed, NotFound
from app.db.session import get_db
from app.models import (
    Comment,
    Ticket,
    TicketPriority,
    TicketStatus,
    TicketStatusHistory,
    User,
    UserRole,
)
from app.schemas.comment import CommentCreate, CommentRead
from app.schemas.common import paginate
from app.schemas.ticket import (
    TicketAssignment,
    TicketCreate,
    TicketRead,
    TicketStatusUpdate,
    TicketUpdate,
)
from app.services import comment as comment_service
from app.services import ticket as ticket_service
from app.services.ai.tasks import classify_ticket_background

router = APIRouter(prefix="/tickets", tags=["tickets"])

SORT_COLUMNS = {
    "created_at": Ticket.created_at,
    "priority": Ticket.priority,
    "sla_due_at": Ticket.sla_due_at,
    "updated_at": Ticket.updated_at,
}


def _ticket_to_read(ticket: Ticket, user: User | None = None) -> TicketRead:
    data = TicketRead.model_validate(ticket).model_dump()
    data["is_overdue"] = ticket.is_overdue
    visible = ticket.comments
    if user is not None and user.role == UserRole.CUSTOMER:
        visible = [c for c in visible if not c.is_internal]
    data["comment_count"] = len(visible)
    return TicketRead(**data)


@router.post("", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    body: TicketCreate,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = await ticket_service.create_ticket(
        db,
        user,
        body.title,
        body.description,
        body.category_id,
        body.priority,
        assigned_agent_id=body.assigned_agent_id,
    )
    # AI classification runs after the response (non-blocking for the user)
    background_tasks.add_task(classify_ticket_background, ticket.id)
    return _ticket_to_read(ticket, user)


@router.get("")
async def list_tickets(
    status_filter: TicketStatus | None = Query(None, alias="status"),
    priority: TicketPriority | None = None,
    category_id: uuid.UUID | None = None,
    assigned_agent_id: str | None = None,  # uuid | "me" | "unassigned"
    reporter_id: uuid.UUID | None = None,
    search: str | None = None,
    is_overdue: bool | None = None,
    sort: str = "-created_at",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Ticket)

    # --- role scoping (docs/04 §4) ---
    if user.role == UserRole.CUSTOMER:
        query = query.where(Ticket.reporter_id == user.id)
    elif user.role == UserRole.AGENT and reporter_id is None:
        pass  # agents view-all

    if status_filter is not None:
        query = query.where(Ticket.status == status_filter)
    if priority is not None:
        query = query.where(Ticket.priority == priority)
    if category_id is not None:
        query = query.where(Ticket.category_id == category_id)
    if reporter_id is not None:
        query = query.where(Ticket.reporter_id == reporter_id)
    if assigned_agent_id is not None:
        if assigned_agent_id == "me":
            query = query.where(Ticket.assigned_agent_id == user.id)
        elif assigned_agent_id == "unassigned":
            query = query.where(Ticket.assigned_agent_id.is_(None))
        else:
            query = query.where(Ticket.assigned_agent_id == uuid.UUID(assigned_agent_id))
    if search:
        pattern = f"%{search}%"
        query = query.where(Ticket.title.ilike(pattern) | Ticket.description.ilike(pattern))
    if is_overdue is not None and is_overdue:
        now = datetime.now(UTC)
        query = query.where(
            Ticket.sla_due_at.isnot(None),
            Ticket.sla_due_at < now,
            Ticket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS]),
        )

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()

    desc = sort.startswith("-")
    column = SORT_COLUMNS.get(sort.lstrip("-"), Ticket.created_at)
    query = query.order_by(column.desc() if desc else column.asc())

    rows = (
        (await db.execute(query.offset((page - 1) * page_size).limit(page_size)))
        .scalars()
        .unique()
        .all()
    )

    return paginate([_ticket_to_read(t, user).model_dump() for t in rows], total, page, page_size)


async def _get_scoped_ticket(ticket_id: uuid.UUID, user: User, db: AsyncSession) -> Ticket:
    ticket = await db.get(Ticket, ticket_id)
    if ticket is None:
        raise NotFound("Ticket not found")
    ticket_service.assert_can_view(user, ticket)
    return ticket


@router.get("/{ticket_id}")
async def get_ticket(
    ticket_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = await _get_scoped_ticket(ticket_id, user, db)
    data = _ticket_to_read(ticket, user).model_dump()
    history = (
        (
            await db.execute(
                select(TicketStatusHistory)
                .where(TicketStatusHistory.ticket_id == ticket_id)
                .order_by(TicketStatusHistory.created_at)
            )
        )
        .scalars()
        .all()
    )
    from app.schemas.ticket import StatusHistoryRead

    data["status_history"] = [StatusHistoryRead.model_validate(h).model_dump() for h in history]
    return data


@router.patch("/{ticket_id}", response_model=TicketRead)
async def update_ticket(
    ticket_id: uuid.UUID,
    body: TicketUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = await _get_scoped_ticket(ticket_id, user, db)
    ticket_service.assert_can_mutate(user, ticket)

    updates = body.model_dump(exclude_unset=True)

    # staff can dismiss AI suggestions
    if updates.pop("clear_ai_suggestions", False):
        if user.role == UserRole.CUSTOMER:
            raise NotAllowed("Customers cannot modify AI suggestions")
        ticket.ai_category_suggestion = None
        ticket.ai_priority_suggestion = None

    # customers may only edit their own open ticket's title/description
    if user.role == UserRole.CUSTOMER:
        if ticket.reporter_id != user.id:
            raise NotFound("Ticket not found")
        if ticket.status != TicketStatus.OPEN:
            raise DomainError("Only open tickets can be edited")
        updates = {k: v for k, v in updates.items() if k in ("title", "description")}

    for field, value in updates.items():
        if value is not None:
            setattr(ticket, field, value)
    await db.commit()
    await db.refresh(ticket)
    return _ticket_to_read(ticket, user)


@router.patch("/{ticket_id}/status")
async def update_status(
    ticket_id: uuid.UUID,
    body: TicketStatusUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = await _get_scoped_ticket(ticket_id, user, db)
    ticket = await ticket_service.change_status(db, user, ticket, body.status, body.note)
    return _ticket_to_read(ticket, user)


@router.patch("/{ticket_id}/assignment")
async def assign(
    ticket_id: uuid.UUID,
    body: TicketAssignment,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    ticket = await _get_scoped_ticket(ticket_id, user, db)
    ticket = await ticket_service.assign_ticket(db, user, ticket, body.assigned_agent_id)
    return _ticket_to_read(ticket, user)


# ---------------------------------------------------------------------------
# Comments (nested under tickets, plus flat /comments/{id} routes in comments.py)
# ---------------------------------------------------------------------------


@router.get("/{ticket_id}/comments")
async def list_comments(
    ticket_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = await _get_scoped_ticket(ticket_id, user, db)
    query = select(Comment).where(Comment.ticket_id == ticket.id).order_by(Comment.created_at)
    if user.role == UserRole.CUSTOMER:
        query = query.where(Comment.is_internal.is_(False))
    rows = (await db.execute(query)).scalars().all()
    return {"items": [CommentRead.model_validate(c).model_dump() for c in rows]}


@router.post(
    "/{ticket_id}/comments", response_model=CommentRead, status_code=status.HTTP_201_CREATED
)
async def add_comment(
    ticket_id: uuid.UUID,
    body: CommentCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = await _get_scoped_ticket(ticket_id, user, db)
    comment = await comment_service.add_comment(db, user, ticket, body.body, body.is_internal)
    return CommentRead.model_validate(comment)

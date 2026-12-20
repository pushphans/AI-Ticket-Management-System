import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_admin, require_staff
from app.core.exceptions import Conflict, DomainError, NotFound
from app.core.security import hash_password
from app.db.session import get_db
from app.models import Ticket, TicketStatus, User, UserRole
from app.schemas.common import paginate
from app.schemas.user import AgentBrief, UserCreate, UserRead, UserUpdate

router = APIRouter(tags=["users"])


@router.get("/users")
async def list_users(
    role: UserRole | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(User)
    if role is not None:
        query = query.where(User.role == role)
    if is_active is not None:
        query = query.where(User.is_active == is_active)
    if search:
        pattern = f"%{search}%"
        query = query.where(User.full_name.ilike(pattern) | User.email.ilike(pattern))

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()

    rows = (
        (
            await db.execute(
                query.order_by(User.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .all()
    )

    return paginate([UserRead.model_validate(u) for u in rows], total, page, page_size)


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def create_user(
    body: UserCreate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    existing = (await db.execute(select(User).where(User.email == body.email))).scalar_one_or_none()
    if existing is not None:
        raise Conflict("A user with this email already exists")

    new_user = User(
        email=body.email,
        full_name=body.full_name,
        hashed_password=hash_password(body.password),
        role=body.role,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


@router.get("/agents")
async def list_agents(
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    """Lightweight agent list for assignment dropdowns, with open ticket counts."""
    open_count = (
        select(
            Ticket.assigned_agent_id,
            func.count(Ticket.id).label("cnt"),
        )
        .where(Ticket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS]))
        .group_by(Ticket.assigned_agent_id)
        .subquery()
    )
    rows = (
        await db.execute(
            select(User, func.coalesce(open_count.c.cnt, 0))
            .join(open_count, open_count.c.assigned_agent_id == User.id, isouter=True)
            .where(User.role.in_([UserRole.AGENT, UserRole.ADMIN]), User.is_active.is_(True))
            .order_by(User.full_name)
        )
    ).all()
    return {
        "items": [
            AgentBrief(
                id=u.id, full_name=u.full_name, email=u.email, open_ticket_count=int(cnt)
            ).model_dump()
            for u, cnt in rows
        ]
    }


@router.get("/users/{user_id}", response_model=UserRead)
async def get_user(
    user_id: uuid.UUID,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    target = await db.get(User, user_id)
    if target is None:
        raise NotFound("User not found")
    return target


@router.patch("/users/{user_id}", response_model=UserRead)
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    if user_id == user.id:
        raise DomainError("You cannot modify your own account here")

    target = await db.get(User, user_id)
    if target is None:
        raise NotFound("User not found")

    updates = body.model_dump(exclude_unset=True)

    # last-admin protection
    demoting_admin = (
        target.role == UserRole.ADMIN and updates.get("role", target.role) != UserRole.ADMIN
    )
    disabling_admin = target.role == UserRole.ADMIN and updates.get("is_active", True) is False
    if demoting_admin or disabling_admin:
        active_admins = (
            await db.execute(
                select(func.count())
                .select_from(User)
                .where(User.role == UserRole.ADMIN, User.is_active.is_(True))
            )
        ).scalar_one()
        if active_admins <= 1:
            raise DomainError("Cannot demote or disable the last active admin")

    for field, value in updates.items():
        setattr(target, field, value)
    await db.commit()
    await db.refresh(target)
    return target

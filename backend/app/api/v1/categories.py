import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_admin
from app.core.exceptions import Conflict, NotFound
from app.db.session import get_db
from app.models import Category, User
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate, slugify

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("")
async def list_categories(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(Category).order_by(Category.name))).scalars().all()
    return {"items": [CategoryRead.model_validate(c).model_dump() for c in rows]}


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
async def create_category(
    body: CategoryCreate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    slug = slugify(body.name)
    existing = (
        await db.execute(
            select(Category).where((Category.name == body.name) | (Category.slug == slug))
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise Conflict("Category already exists")

    category = Category(name=body.name, slug=slug, description=body.description)
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return category


@router.patch("/{category_id}", response_model=CategoryRead)
async def update_category(
    category_id: uuid.UUID,
    body: CategoryUpdate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    category = await db.get(Category, category_id)
    if category is None:
        raise NotFound("Category not found")

    updates = body.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"]:
        updates["slug"] = slugify(updates["name"])
    for field, value in updates.items():
        setattr(category, field, value)
    await db.commit()
    await db.refresh(category)
    return category

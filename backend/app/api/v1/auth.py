import uuid

import jwt
from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.exceptions import Conflict, InvalidCredentials, UserDisabled
from app.core.rate_limit import rate_limit
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models import User, UserRole
from app.schemas.token import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
)
from app.schemas.user import UserRead

router = APIRouter(prefix="/auth", tags=["auth"])

# Same message for every login failure (user-enumeration safety)
INVALID_CREDENTIALS = InvalidCredentials("Invalid email or password")


@router.post(
    "/register",
    response_model=TokenPair,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("5/minute"))],
)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = (await db.execute(select(User).where(User.email == body.email))).scalar_one_or_none()
    if existing is not None:
        raise Conflict("A user with this email already exists")

    # role is intentionally forced to customer: agents/admins are created by admins
    user = User(
        email=body.email,
        full_name=body.full_name,
        hashed_password=hash_password(body.password),
        role=UserRole.CUSTOMER,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return TokenPair(
        access_token=create_access_token(str(user.id), user.role),
        refresh_token=create_refresh_token(str(user.id)),
        user=UserRead.model_validate(user),
    )


@router.post("/login", response_model=TokenPair, dependencies=[Depends(rate_limit("10/minute"))])
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.email == body.email))).scalar_one_or_none()
    if user is None or not verify_password(body.password, user.hashed_password):
        raise INVALID_CREDENTIALS
    if not user.is_active:
        raise UserDisabled("User account is disabled")

    return TokenPair(
        access_token=create_access_token(str(user.id), user.role),
        refresh_token=create_refresh_token(str(user.id)),
        user=UserRead.model_validate(user),
    )


@router.post("/refresh", dependencies=[Depends(rate_limit("30/minute"))])
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        payload = decode_token(body.refresh_token)
    except jwt.PyJWTError:
        raise INVALID_CREDENTIALS from None
    if payload.get("type") != "refresh":
        raise INVALID_CREDENTIALS

    try:
        user = await db.get(User, uuid.UUID(payload["sub"]))
    except ValueError:
        raise INVALID_CREDENTIALS from None
    if user is None or not user.is_active:
        raise INVALID_CREDENTIALS

    return {
        "access_token": create_access_token(str(user.id), user.role),
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserRead)
async def me(user: User = Depends(get_current_user)):
    return user


@router.post("/change-password", dependencies=[Depends(rate_limit("10/minute"))])
async def change_password(
    body: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(body.current_password, user.hashed_password):
        raise INVALID_CREDENTIALS
    user.hashed_password = hash_password(body.new_password)
    await db.commit()
    return {"detail": "Password updated"}

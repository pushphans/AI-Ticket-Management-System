"""Idempotent seed: admin user + demo categories. Run: python -m app.db.seed"""

import asyncio

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import async_session_maker, engine
from app.models import Base, Category, User, UserRole

CATEGORIES = [
    ("Hardware", "hardware", "Laptops, desktops, printers, peripherals"),
    ("Software", "software", "Applications, installs, crashes, licenses"),
    ("Network & Connectivity", "network-connectivity", "Wi-Fi, VPN, internet issues"),
    ("Access & Permissions", "access-permissions", "Account access, password resets, permissions"),
    ("Email", "email", "Mailbox issues, distribution lists, spam"),
    ("Other", "other", "Anything that does not fit elsewhere"),
]


async def seed() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_maker() as session:
        # admin user
        admin = (
            await session.execute(select(User).where(User.email == "admin@tms.dev"))
        ).scalar_one_or_none()
        if admin is None:
            session.add(
                User(
                    email="admin@tms.dev",
                    full_name="Admin",
                    hashed_password=hash_password(settings.seed_admin_password),
                    role=UserRole.ADMIN,
                )
            )

        # categories
        existing = {c.slug for c in (await session.execute(select(Category))).scalars()}
        for name, slug, desc in CATEGORIES:
            if slug not in existing:
                session.add(Category(name=name, slug=slug, description=desc))

        await session.commit()
    print("Seed complete: admin user + categories ready.")


if __name__ == "__main__":
    asyncio.run(seed())

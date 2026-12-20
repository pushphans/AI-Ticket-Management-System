"""Test fixtures: real PostgreSQL test DB (ai_tms_test).

- Schema created once per session, tables truncated between tests.
- The app's get_db dependency is overridden to use the test engine,
  so requests and assertions share the same database.
"""

import os

# Tests must stay deterministic and offline: force the heuristic AI provider
# even when .env enables a live provider (nvidia/openai).
os.environ["AI_PROVIDER"] = "heuristic"

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.session import get_db
from app.main import app
from app.models import Base, Category

TEST_DB_URL = "postgresql+asyncpg://postgres:root@localhost:5432/ai_tms_test"

SEED_CATEGORIES = [
    ("Hardware", "hardware"),
    ("Software", "software"),
    ("Network & Connectivity", "network-connectivity"),
    ("Access & Permissions", "access-permissions"),
    ("Email", "email"),
    ("Other", "other"),
]


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """Keep rate-limit buckets clean between tests (isolation)."""
    from app.core.rate_limit import limiter

    limiter.reset()
    yield
    limiter.reset()


@pytest_asyncio.fixture(scope="session")
async def engine():
    eng = create_async_engine(TEST_DB_URL, echo=False)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await eng.dispose()


@pytest_asyncio.fixture
async def session_factory(engine) -> async_sessionmaker[AsyncSession]:
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    # seed categories once per test (cheap, idempotent)
    async with maker() as session:
        for name, slug in SEED_CATEGORIES:
            exists = await session.execute(
                text("SELECT 1 FROM categories WHERE slug = :slug"), {"slug": slug}
            )
            if exists.scalar() is None:
                session.add(Category(name=name, slug=slug))
        await session.commit()
    yield maker
    # truncate all tables after each test
    async with maker() as session:
        for table in reversed(Base.metadata.sorted_tables):
            await session.execute(text(f'TRUNCATE "{table.name}" CASCADE'))
        await session.commit()


@pytest_asyncio.fixture
async def db_session(session_factory) -> AsyncGenerator[AsyncSession, None]:
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def client(session_factory, monkeypatch) -> AsyncGenerator[AsyncClient, None]:
    # background tasks (e.g. AI classification) create their own sessions via
    # app.db.session.async_session_maker — point that at the test DB too
    from app.db import session as db_session_module

    monkeypatch.setattr(db_session_module, "async_session_maker", session_factory)

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

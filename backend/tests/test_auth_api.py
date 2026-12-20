"""Auth + RBAC API tests (docs/04 §2, docs/05)."""

import pytest

pytestmark = pytest.mark.anyio


async def _register(client, email="user@example.com", password="Secret123!", name="Test User"):
    return await client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": password},
    )


async def _login(client, email="user@example.com", password="Secret123!"):
    return await client.post("/api/v1/auth/login", json={"email": email, "password": password})


async def _make_admin(client, session_factory, email="admin@example.com"):
    """Create an admin directly in DB (admin accounts cannot self-register)."""
    from app.core.security import hash_password
    from app.models import User, UserRole

    async with session_factory() as session:
        user = User(
            email=email,
            full_name="Admin User",
            hashed_password=hash_password("AdminPass1!"),
            role=UserRole.ADMIN,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


async def test_register_creates_customer_and_returns_tokens(client):
    resp = await _register(client)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["user"]["role"] == "customer"
    assert body["user"]["email"] == "user@example.com"
    assert "access_token" in body and "refresh_token" in body
    assert "hashed_password" not in str(body)


async def test_register_duplicate_email_conflict(client):
    assert (await _register(client)).status_code == 201
    resp = await _register(client)
    assert resp.status_code == 409


async def test_register_weak_password_rejected(client):
    resp = await _register(client, password="short")
    assert resp.status_code == 422


async def test_register_cannot_choose_role(client):
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "sneaky@example.com",
            "full_name": "Sneaky",
            "password": "Secret123!",
            "role": "admin",
        },
    )
    # extra field ignored OR rejected; either way user must be customer
    if resp.status_code == 201:
        assert resp.json()["user"]["role"] == "customer"
    else:
        assert resp.status_code == 422


async def test_login_success_and_bad_credentials(client):
    await _register(client)
    resp = await _login(client)
    assert resp.status_code == 200
    assert resp.json()["user"]["email"] == "user@example.com"

    bad = await _login(client, password="WrongPass1!")
    assert bad.status_code == 401
    assert bad.json()["detail"] == "Invalid email or password"

    no_user = await _login(client, email="nobody@example.com")
    assert no_user.status_code == 401
    assert no_user.json()["detail"] == "Invalid email or password"


async def test_login_disabled_user_forbidden(client, session_factory):
    from app.models import User

    await _register(client)
    async with session_factory() as session:
        from sqlalchemy import select

        user = (
            await session.execute(select(User).where(User.email == "user@example.com"))
        ).scalar_one()
        user.is_active = False
        await session.commit()

    resp = await _login(client)
    assert resp.status_code == 403
    assert resp.json()["code"] == "user_disabled"


async def test_me_requires_auth(client):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401


async def test_me_returns_current_user(client):
    await _register(client)
    tokens = (await _login(client)).json()
    resp = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )
    assert resp.status_code == 200
    assert resp.json()["email"] == "user@example.com"


async def test_refresh_token_cannot_access_api(client):
    await _register(client)
    tokens = (await _login(client)).json()
    resp = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['refresh_token']}"}
    )
    assert resp.status_code == 401


async def test_refresh_issues_new_access_token(client):
    await _register(client)
    tokens = (await _login(client)).json()
    resp = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


async def test_change_password(client):
    await _register(client)
    tokens = (await _login(client)).json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    bad = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "Nope1234!", "new_password": "NewSecret1!"},
        headers=headers,
    )
    assert bad.status_code == 401

    ok = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "Secret123!", "new_password": "NewSecret1!"},
        headers=headers,
    )
    assert ok.status_code == 200

    # old password no longer works
    assert (await _login(client, password="Secret123!")).status_code == 401
    assert (await _login(client, password="NewSecret1!")).status_code == 200


async def test_customer_cannot_list_users(client):
    await _register(client)
    tokens = (await _login(client)).json()
    resp = await client.get(
        "/api/v1/users", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )
    assert resp.status_code == 403


async def test_admin_can_create_agent_and_list_users(client, session_factory):
    await _make_admin(client, session_factory)
    tokens = (await _login(client, email="admin@example.com", password="AdminPass1!")).json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    resp = await client.post(
        "/api/v1/users",
        json={
            "email": "agent@example.com",
            "full_name": "Agent Person",
            "password": "AgentPass1!",
            "role": "agent",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["role"] == "agent"

    listing = await client.get("/api/v1/users", headers=headers)
    assert listing.status_code == 200
    emails = {u["email"] for u in listing.json()["items"]}
    assert "agent@example.com" in emails and "admin@example.com" in emails


async def test_admin_cannot_modify_self(client, session_factory):
    admin = await _make_admin(client, session_factory)
    tokens = (await _login(client, email="admin@example.com", password="AdminPass1!")).json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    resp = await client.patch(
        f"/api/v1/users/{admin.id}", json={"is_active": False}, headers=headers
    )
    assert resp.status_code == 400

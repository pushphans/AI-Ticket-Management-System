"""Dashboard analytics endpoints (docs/04 §8)."""

import pytest

from tests.test_tickets_api import _auth, _make_staff, _register_and_login

pytestmark = pytest.mark.anyio


@pytest.fixture
async def dash_world(client, session_factory):
    cust = await _register_and_login(client, "cust@example.com", name="Customer Person")
    await _make_staff(client, session_factory, "admin@example.com", "admin")
    agent_db = await _make_staff(client, session_factory, "agent@example.com", "agent")
    admin = await _register_and_login(client, "admin@example.com", password="StaffPass1!")
    agent = await _register_and_login(client, "agent@example.com", password="StaffPass1!")
    cats = await client.get("/api/v1/categories", headers=_auth(cust))
    return {
        "customer": cust,
        "agent": agent,
        "admin": admin,
        "agent_db": agent_db,
        "category_id": cats.json()["items"][0]["id"],
    }


async def _create(client, token, category_id, title="T", priority="medium"):
    resp = await client.post(
        "/api/v1/tickets",
        json={"title": title, "description": "d", "category_id": category_id, "priority": priority},
        headers=_auth(token),
    )
    return resp.json()


async def test_admin_dashboard_counts(client, dash_world):
    w = dash_world
    await _create(client, w["customer"], w["category_id"], "one", "high")
    await _create(client, w["customer"], w["category_id"], "two", "low")

    resp = await client.get("/api/v1/dashboard/admin", headers=_auth(w["admin"]))
    assert resp.status_code == 200
    body = resp.json()
    assert body["totals"]["all"] == 2
    assert body["by_status"]["open"] == 2
    assert body["by_priority"]["high"] == 1
    assert body["by_priority"]["low"] == 1
    assert isinstance(body["by_category"], list)
    assert isinstance(body["agent_workload"], list)


async def test_agent_dashboard_scoped_to_me(client, dash_world):
    w = dash_world
    await _create(client, w["customer"], w["category_id"], "mine")
    tid = (await client.get("/api/v1/tickets?search=mine", headers=_auth(w["customer"]))).json()[
        "items"
    ][0]["id"]
    await client.patch(
        f"/api/v1/tickets/{tid}/assignment",
        json={"assigned_agent_id": str(w["agent_db"].id)},
        headers=_auth(w["admin"]),
    )
    await _create(client, w["customer"], w["category_id"], "other")

    resp = await client.get("/api/v1/dashboard/agent", headers=_auth(w["agent"]))
    assert resp.status_code == 200
    body = resp.json()
    assert body["assigned_open"] == 1
    assert body["unassigned_open"] == 1


async def test_customer_dashboard_scoped_to_own(client, dash_world):
    w = dash_world
    await _create(client, w["customer"], w["category_id"], "my ticket")

    resp = await client.get("/api/v1/dashboard/customer", headers=_auth(w["customer"]))
    assert resp.status_code == 200
    assert resp.json()["by_status"]["open"] == 1


async def test_dashboard_requires_right_role(client, dash_world):
    w = dash_world
    # customer cannot see admin dashboard
    resp = await client.get("/api/v1/dashboard/admin", headers=_auth(w["customer"]))
    assert resp.status_code == 403
    # agent cannot see admin dashboard
    resp = await client.get("/api/v1/dashboard/admin", headers=_auth(w["agent"]))
    assert resp.status_code == 403
    # agent cannot see customer dashboard
    resp = await client.get("/api/v1/dashboard/customer", headers=_auth(w["agent"]))
    assert resp.status_code == 403


async def test_dashboard_requires_auth(client):
    resp = await client.get("/api/v1/dashboard/admin")
    assert resp.status_code == 401

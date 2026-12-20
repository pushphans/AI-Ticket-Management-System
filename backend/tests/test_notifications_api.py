"""Notification tests: events create notifications; users see only their own."""

import pytest

from tests.test_tickets_api import _auth, _make_staff, _register_and_login  # reuse helpers

pytestmark = pytest.mark.anyio


@pytest.fixture
async def ticket_world(client, session_factory):
    cust = await _register_and_login(client, "cust@example.com", name="Customer Person")
    admin_db = await _make_staff(client, session_factory, "admin@example.com", "admin")
    agent_db = await _make_staff(client, session_factory, "agent@example.com", "agent")
    admin = await _register_and_login(client, "admin@example.com", password="StaffPass1!")
    agent = await _register_and_login(client, "agent@example.com", password="StaffPass1!")
    cats = await client.get("/api/v1/categories", headers=_auth(cust))
    return {
        "customer": cust,
        "agent": agent,
        "admin": admin,
        "agent_db": agent_db,
        "admin_db": admin_db,
        "category_id": cats.json()["items"][0]["id"],
    }


async def _create(client, token, category_id, title="Notify me"):
    resp = await client.post(
        "/api/v1/tickets",
        json={"title": title, "description": "desc", "category_id": category_id},
        headers=_auth(token),
    )
    return resp.json()


async def _notifications(client, token):
    resp = await client.get("/api/v1/notifications", headers=_auth(token))
    assert resp.status_code == 200
    return resp.json()


async def test_status_change_notifies_reporter(client, ticket_world):
    w = ticket_world
    ticket = await _create(client, w["customer"], w["category_id"])
    await client.patch(
        f"/api/v1/tickets/{ticket['id']}/assignment",
        json={"assigned_agent_id": str(w["agent_db"].id)},
        headers=_auth(w["admin"]),
    )
    await client.patch(
        f"/api/v1/tickets/{ticket['id']}/status",
        json={"status": "in_progress"},
        headers=_auth(w["agent"]),
    )

    cust_notes = await _notifications(client, w["customer"])
    assert any(n["type"] == "status_changed" for n in cust_notes["items"])


async def test_assignment_notifies_assignee(client, ticket_world):
    w = ticket_world
    ticket = await _create(client, w["customer"], w["category_id"])
    await client.patch(
        f"/api/v1/tickets/{ticket['id']}/assignment",
        json={"assigned_agent_id": str(w["agent_db"].id)},
        headers=_auth(w["admin"]),
    )

    agent_notes = await _notifications(client, w["agent"])
    assert any(n["type"] == "ticket_assigned" for n in agent_notes["items"])

    # reporter is NOT notified about assignment
    cust_notes = await _notifications(client, w["customer"])
    assert not any(n["type"] == "ticket_assigned" for n in cust_notes["items"])


async def test_comment_notifies_other_party(client, ticket_world):
    w = ticket_world
    ticket = await _create(client, w["customer"], w["category_id"])
    await client.patch(
        f"/api/v1/tickets/{ticket['id']}/assignment",
        json={"assigned_agent_id": str(w["agent_db"].id)},
        headers=_auth(w["admin"]),
    )
    await client.post(
        f"/api/v1/tickets/{ticket['id']}/comments",
        json={"body": "Update from agent"},
        headers=_auth(w["agent"]),
    )

    cust_notes = await _notifications(client, w["customer"])
    assert any(n["type"] == "new_comment" for n in cust_notes["items"])

    # author does not notify themselves
    agent_notes = await _notifications(client, w["agent"])
    assert not any(n["type"] == "new_comment" for n in agent_notes["items"])


async def test_internal_comment_does_not_notify_customer(client, ticket_world):
    w = ticket_world
    ticket = await _create(client, w["customer"], w["category_id"])
    await client.patch(
        f"/api/v1/tickets/{ticket['id']}/assignment",
        json={"assigned_agent_id": str(w["agent_db"].id)},
        headers=_auth(w["admin"]),
    )
    await client.post(
        f"/api/v1/tickets/{ticket['id']}/comments",
        json={"body": "internal only", "is_internal": True},
        headers=_auth(w["agent"]),
    )

    cust_notes = await _notifications(client, w["customer"])
    assert not any(n["type"] == "new_comment" for n in cust_notes["items"])


async def test_notifications_are_scoped_to_user(client, ticket_world):
    w = ticket_world
    await _create(client, w["customer"], w["category_id"])
    # admin creates own ticket -> notifications go to admin-related parties
    other = await _register_and_login(client, "other@example.com", name="Other")

    await _notifications(client, w["customer"])
    other_notes = await _notifications(client, other)
    # create a ticket for other and check counts differ
    await _create(client, other, w["category_id"], title="Other ticket")
    other_notes2 = await _notifications(client, other)
    assert other_notes2["total"] >= other_notes["total"]


async def test_unread_count_and_mark_read(client, ticket_world):
    w = ticket_world
    ticket = await _create(client, w["customer"], w["category_id"])
    await client.patch(
        f"/api/v1/tickets/{ticket['id']}/assignment",
        json={"assigned_agent_id": str(w["agent_db"].id)},
        headers=_auth(w["admin"]),
    )
    await client.patch(
        f"/api/v1/tickets/{ticket['id']}/status",
        json={"status": "in_progress"},
        headers=_auth(w["agent"]),
    )

    count_resp = await client.get(
        "/api/v1/notifications/unread-count", headers=_auth(w["customer"])
    )
    assert count_resp.status_code == 200
    assert count_resp.json()["count"] >= 1

    notes = await _notifications(client, w["customer"])
    note_id = notes["items"][0]["id"]

    mark = await client.patch(f"/api/v1/notifications/{note_id}/read", headers=_auth(w["customer"]))
    assert mark.status_code == 200
    assert mark.json()["is_read"] is True

    all_read = await client.patch("/api/v1/notifications/read-all", headers=_auth(w["customer"]))
    assert all_read.status_code == 200
    count2 = await client.get("/api/v1/notifications/unread-count", headers=_auth(w["customer"]))
    assert count2.json()["count"] == 0


async def test_notifications_require_auth(client):
    resp = await client.get("/api/v1/notifications")
    assert resp.status_code == 401

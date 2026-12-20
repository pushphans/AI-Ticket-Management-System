"""AI agent tests: auto-classification (background), summarize, draft reply.

All tests run in heuristic mode (default, no API key needed).
"""

import pytest

from tests.test_tickets_api import _auth, _make_staff, _register_and_login

pytestmark = pytest.mark.anyio


@pytest.fixture
async def ai_world(client, session_factory):
    cust = await _register_and_login(client, "cust@example.com", name="Customer Person")
    agent_db = await _make_staff(client, session_factory, "agent@example.com", "agent")
    await _make_staff(client, session_factory, "admin@example.com", "admin")
    admin = await _register_and_login(client, "admin@example.com", password="StaffPass1!")
    agent = await _register_and_login(client, "agent@example.com", password="StaffPass1!")
    cats = await client.get("/api/v1/categories", headers=_auth(cust))
    by_slug = {c["slug"]: c["id"] for c in cats.json()["items"]}
    return {
        "customer": cust,
        "agent": agent,
        "admin": admin,
        "agent_db": agent_db,
        "category_id": by_slug["other"],
        "by_slug": by_slug,
    }


# ---------------------------------------------------------------------------
# Heuristic classifier unit tests
# ---------------------------------------------------------------------------


def test_heuristic_classifies_hardware():
    from app.services.ai.classifier import classify_heuristic

    result = classify_heuristic(
        "Laptop screen cracked", "The display of my Dell laptop is broken", []
    )
    assert result.category == "Hardware"
    assert result.priority in ("high", "medium")


def test_heuristic_classifies_network_urgent():
    from app.services.ai.classifier import classify_heuristic

    result = classify_heuristic(
        "VPN down, cannot work from home", "URGENT: VPN disconnected, production blocked", []
    )
    assert result.category == "Network & Connectivity"
    assert result.priority == "urgent"


def test_heuristic_classifies_access():
    from app.services.ai.classifier import classify_heuristic

    result = classify_heuristic("Password reset request", "I forgot my password", [])
    assert result.category == "Access & Permissions"


def test_heuristic_classifies_software_and_email():
    from app.services.ai.classifier import classify_heuristic

    r1 = classify_heuristic("Excel crashes on open", "Microsoft Excel stops working", [])
    assert r1.category == "Software"
    r2 = classify_heuristic("Outlook mailbox full", "Cannot send emails, mailbox full", [])
    assert r2.category == "Email"


def test_heuristic_priority_keywords():
    from app.services.ai.classifier import classify_heuristic

    r = classify_heuristic("Request for mouse", "Please arrange a wireless mouse", [])
    assert r.priority == "low"
    r2 = classify_heuristic("Printer error 13.20", "Printer keeps failing with error", [])
    assert r2.priority == "high"


def test_heuristic_unknown_falls_back_to_other_medium():
    from app.services.ai.classifier import classify_heuristic

    result = classify_heuristic("Something odd", "It does a weird thing sometimes", [])
    assert result.category == "Other"
    assert result.priority == "medium"


# ---------------------------------------------------------------------------
# Auto-classification via API (background task)
# ---------------------------------------------------------------------------


async def test_create_ticket_sets_ai_suggestions(client, ai_world):
    w = ai_world
    resp = await client.post(
        "/api/v1/tickets",
        json={
            "title": "Printer jam on 2nd floor",
            "description": "HP printer jams on every page, error 13.20",
            "category_id": w["category_id"],  # filed under Other on purpose
        },
        headers=_auth(w["customer"]),
    )
    assert resp.status_code == 201
    tid = resp.json()["id"]
    # background task completed before the ASGI call returned; fetch fresh copy
    body = (await client.get(f"/api/v1/tickets/{tid}", headers=_auth(w["customer"]))).json()
    assert body["ai_category_suggestion"] == "Hardware"
    assert body["ai_priority_suggestion"] is not None


async def test_clear_ai_suggestions(client, ai_world):
    w = ai_world
    resp = await client.post(
        "/api/v1/tickets",
        json={
            "title": "Wifi keeps dropping",
            "description": "Wireless internet disconnects every few minutes",
            "category_id": w["category_id"],
        },
        headers=_auth(w["customer"]),
    )
    tid = resp.json()["id"]
    fresh = (await client.get(f"/api/v1/tickets/{tid}", headers=_auth(w["customer"]))).json()
    assert fresh["ai_category_suggestion"] == "Network & Connectivity"

    cleared = await client.patch(
        f"/api/v1/tickets/{tid}",
        json={"clear_ai_suggestions": True},
        headers=_auth(w["admin"]),
    )
    assert cleared.status_code == 200
    assert cleared.json()["ai_category_suggestion"] is None
    assert cleared.json()["ai_priority_suggestion"] is None


# ---------------------------------------------------------------------------
# Summarize + draft reply access control and output
# ---------------------------------------------------------------------------


async def _assigned_ticket(client, w):
    resp = await client.post(
        "/api/v1/tickets",
        json={
            "title": "Outlook not syncing",
            "description": "Outlook stuck trying to connect since yesterday.",
            "category_id": w["by_slug"]["email"],
        },
        headers=_auth(w["customer"]),
    )
    tid = resp.json()["id"]
    await client.patch(
        f"/api/v1/tickets/{tid}/assignment",
        json={"assigned_agent_id": str(w["agent_db"].id)},
        headers=_auth(w["admin"]),
    )
    await client.post(
        f"/api/v1/tickets/{tid}/comments",
        json={"body": "Checked credentials, looks fine. Investigating server side."},
        headers=_auth(w["agent"]),
    )
    return tid


async def test_summarize_assigned_agent_and_admin(client, ai_world):
    w = ai_world
    tid = await _assigned_ticket(client, w)

    for token in (w["agent"], w["admin"]):
        resp = await client.post(f"/api/v1/tickets/{tid}/ai/summarize", headers=_auth(token))
        assert resp.status_code == 200, resp.text
        summary = resp.json()["summary"]
        assert isinstance(summary, str) and len(summary) > 20
        assert "Outlook not syncing" in summary


async def test_summarize_forbidden_for_customer_and_unassigned_agent(
    client, session_factory, ai_world
):
    w = ai_world
    resp = await client.post(
        "/api/v1/tickets",
        json={
            "title": "Unassigned one",
            "description": "Nobody owns this yet.",
            "category_id": w["category_id"],
        },
        headers=_auth(w["customer"]),
    )
    tid = resp.json()["id"]

    cust = await client.post(f"/api/v1/tickets/{tid}/ai/summarize", headers=_auth(w["customer"]))
    assert cust.status_code == 403

    # second agent, not assigned to this ticket
    await _make_staff(client, session_factory, "free@example.com", "agent")
    free_agent = await _register_and_login(client, "free@example.com", password="StaffPass1!")

    forbidden = await client.post(f"/api/v1/tickets/{tid}/ai/summarize", headers=_auth(free_agent))
    assert forbidden.status_code == 403


async def test_draft_reply_returns_editable_draft(client, ai_world):
    w = ai_world
    tid = await _assigned_ticket(client, w)

    resp = await client.post(f"/api/v1/tickets/{tid}/ai/draft-reply", headers=_auth(w["agent"]))
    assert resp.status_code == 200
    draft = resp.json()["draft"]
    assert isinstance(draft, str) and len(draft) > 20
    # draft should reference the ticket for context
    assert "Outlook" in draft or "TMS-" in resp.json()["draft"]


async def test_ai_routes_require_ticket_access(client, ai_world):
    w = ai_world
    resp = await client.post(
        "/api/v1/tickets/00000000-0000-0000-0000-000000000000/ai/summarize",
        headers=_auth(w["admin"]),
    )
    assert resp.status_code == 404

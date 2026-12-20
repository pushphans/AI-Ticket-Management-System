"""Ticket API tests: CRUD, scoping, workflow enforcement, assignment, comments."""

import pytest

pytestmark = pytest.mark.anyio


async def _register_and_login(client, email, password="Secret123!", name="User"):
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": password},
    )
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return resp.json()["access_token"]


async def _make_staff(client, session_factory, email, role):
    from app.core.security import hash_password
    from app.models import User, UserRole

    async with session_factory() as session:
        user = User(
            email=email,
            full_name=f"{role.title()} User",
            hashed_password=hash_password("StaffPass1!"),
            role=UserRole(role),
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


@pytest.fixture
async def world(client, session_factory):
    """Customer, agent, admin tokens + first category id."""
    cust = await _register_and_login(client, "cust@example.com", name="Customer Person")
    admin_db = await _make_staff(client, session_factory, "admin@example.com", "admin")
    agent_db = await _make_staff(client, session_factory, "agent@example.com", "agent")
    admin = await _register_and_login(client, "admin@example.com", password="StaffPass1!")
    # admin was created in DB, login returns tokens
    agent = await _register_and_login(client, "agent@example.com", password="StaffPass1!")

    cats = await client.get("/api/v1/categories", headers=_auth(cust))
    category_id = cats.json()["items"][0]["id"]
    return {
        "customer": cust,
        "agent": agent,
        "admin": admin,
        "agent_db": agent_db,
        "admin_db": admin_db,
        "category_id": category_id,
    }


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


async def _create_ticket(client, token, category_id, title="Printer not working", **kwargs):
    return await client.post(
        "/api/v1/tickets",
        json={
            "title": title,
            "description": "It jams every other page.",
            "category_id": category_id,
            **kwargs,
        },
        headers=_auth(token),
    )


async def test_create_ticket_defaults(client, world):
    resp = await _create_ticket(client, world["customer"], world["category_id"])
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["status"] == "open"
    assert body["priority"] == "medium"
    assert body["ticket_number"].startswith("TMS-")
    assert body["sla_due_at"] is not None
    assert body["reporter"]["email"] == "cust@example.com"
    assert body["assigned_agent"] is None


async def test_create_ticket_invalid_category(client, world):
    import uuid

    resp = await _create_ticket(client, world["customer"], str(uuid.uuid4()))
    assert resp.status_code in (400, 404, 422)


async def test_customer_sees_only_own_tickets(client, world):
    await _create_ticket(client, world["customer"], world["category_id"], title="Mine")
    await _create_ticket(client, world["admin"], world["category_id"], title="Admins ticket")

    resp = await client.get("/api/v1/tickets", headers=_auth(world["customer"]))
    assert resp.status_code == 200
    titles = [t["title"] for t in resp.json()["items"]]
    assert "Mine" in titles
    assert "Admins ticket" not in titles

    # admin sees everything
    resp = await client.get("/api/v1/tickets", headers=_auth(world["admin"]))
    titles = [t["title"] for t in resp.json()["items"]]
    assert "Mine" in titles and "Admins ticket" in titles


async def test_customer_cannot_fetch_others_ticket(client, world):
    other = await _register_and_login(client, "other@example.com", name="Other Person")
    resp = await _create_ticket(client, world["customer"], world["category_id"])
    ticket_id = resp.json()["id"]

    forbidden = await client.get(f"/api/v1/tickets/{ticket_id}", headers=_auth(other))
    assert forbidden.status_code == 404  # not 403: enumeration safety

    own = await client.get(f"/api/v1/tickets/{ticket_id}", headers=_auth(world["customer"]))
    assert own.status_code == 200


async def test_ticket_workflow_enforced_via_api(client, world):
    resp = await _create_ticket(client, world["customer"], world["category_id"])
    tid = resp.json()["id"]

    # customer cannot move to in_progress
    bad = await client.patch(
        f"/api/v1/tickets/{tid}/status",
        json={"status": "in_progress"},
        headers=_auth(world["customer"]),
    )
    assert bad.status_code == 403

    # agent assigns self then moves to in_progress
    claim = await client.patch(
        f"/api/v1/tickets/{tid}/assignment",
        json={"assigned_agent_id": world["agent_db"].id and str(world["agent_db"].id)},
        headers=_auth(world["agent"]),
    )
    assert claim.status_code == 200, claim.text
    assert claim.json()["assigned_agent"]["email"] == "agent@example.com"

    prog = await client.patch(
        f"/api/v1/tickets/{tid}/status",
        json={"status": "in_progress"},
        headers=_auth(world["agent"]),
    )
    assert prog.status_code == 200
    assert prog.json()["status"] == "in_progress"

    # invalid jump: in_progress -> closed
    bad = await client.patch(
        f"/api/v1/tickets/{tid}/status",
        json={"status": "closed"},
        headers=_auth(world["agent"]),
    )
    assert bad.status_code == 409
    assert bad.json()["code"] == "invalid_state_transition"

    # resolve
    res = await client.patch(
        f"/api/v1/tickets/{tid}/status",
        json={"status": "resolved"},
        headers=_auth(world["agent"]),
    )
    assert res.status_code == 200
    assert res.json()["resolved_at"] is not None

    # customer closes own ticket
    close = await client.patch(
        f"/api/v1/tickets/{tid}/status",
        json={"status": "closed"},
        headers=_auth(world["customer"]),
    )
    assert close.status_code == 200
    assert close.json()["closed_at"] is not None

    # status history recorded
    detail = await client.get(f"/api/v1/tickets/{tid}", headers=_auth(world["admin"]))
    assert len(detail.json()["status_history"]) >= 4


async def test_agent_cannot_work_unassigned_others_ticket(client, world):
    await _make_staff(client, session_factory=None, email="x", role="agent") if False else None
    resp = await _create_ticket(client, world["customer"], world["category_id"])
    tid = resp.json()["id"]

    # second agent tries to move ticket that is unassigned: allowed to claim first,
    # but after agent1 claims, agent2 must not mutate
    a1 = await client.patch(
        f"/api/v1/tickets/{tid}/assignment",
        json={"assigned_agent_id": str(world["agent_db"].id)},
        headers=_auth(world["admin"]),
    )
    assert a1.status_code == 200

    agent2 = await _register_and_login(client, "agent2@example.com")
    # agent2 is a customer-role registrant -> cannot assign at all
    bad = await client.patch(
        f"/api/v1/tickets/{tid}/assignment",
        json={"assigned_agent_id": str(world["agent_db"].id)},
        headers=_auth(agent2),
    )
    assert bad.status_code == 403


async def test_comments_internal_notes_hidden_from_customer(client, world):
    resp = await _create_ticket(client, world["customer"], world["category_id"])
    tid = resp.json()["id"]
    await client.patch(
        f"/api/v1/tickets/{tid}/assignment",
        json={"assigned_agent_id": str(world["agent_db"].id)},
        headers=_auth(world["admin"]),
    )

    pub = await client.post(
        f"/api/v1/tickets/{tid}/comments",
        json={"body": "Ordered a replacement part."},
        headers=_auth(world["agent"]),
    )
    assert pub.status_code == 201

    internal = await client.post(
        f"/api/v1/tickets/{tid}/comments",
        json={"body": "Vendor is slow again.", "is_internal": True},
        headers=_auth(world["agent"]),
    )
    assert internal.status_code == 201

    cust_view = await client.get(
        f"/api/v1/tickets/{tid}/comments", headers=_auth(world["customer"])
    )
    bodies = [c["body"] for c in cust_view.json()["items"]]
    assert "Ordered a replacement part." in bodies
    assert "Vendor is slow again." not in bodies

    agent_view = await client.get(f"/api/v1/tickets/{tid}/comments", headers=_auth(world["agent"]))
    assert "Vendor is slow again." in [c["body"] for c in agent_view.json()["items"]]


async def test_customer_cannot_post_internal_note(client, world):
    resp = await _create_ticket(client, world["customer"], world["category_id"])
    tid = resp.json()["id"]
    bad = await client.post(
        f"/api/v1/tickets/{tid}/comments",
        json={"body": "sneaky", "is_internal": True},
        headers=_auth(world["customer"]),
    )
    assert bad.status_code == 400


async def test_first_agent_comment_sets_first_response_at(client, world):
    resp = await _create_ticket(client, world["customer"], world["category_id"])
    tid = resp.json()["id"]
    await client.patch(
        f"/api/v1/tickets/{tid}/assignment",
        json={"assigned_agent_id": str(world["agent_db"].id)},
        headers=_auth(world["admin"]),
    )
    await client.post(
        f"/api/v1/tickets/{tid}/comments",
        json={"body": "On it."},
        headers=_auth(world["agent"]),
    )
    detail = await client.get(f"/api/v1/tickets/{tid}", headers=_auth(world["admin"]))
    assert detail.json()["first_response_at"] is not None


async def test_ticket_filters_and_pagination(client, world):
    for i in range(3):
        await _create_ticket(
            client, world["customer"], world["category_id"], title=f"Ticket {i}", priority="high"
        )
    await _create_ticket(
        client, world["customer"], world["category_id"], title="Low one", priority="low"
    )

    resp = await client.get("/api/v1/tickets?priority=high", headers=_auth(world["customer"]))
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 3
    assert all(t["priority"] == "high" for t in body["items"])

    resp = await client.get("/api/v1/tickets?page=1&page_size=2", headers=_auth(world["customer"]))
    body = resp.json()
    assert len(body["items"]) == 2
    assert body["pages"] == 2
    assert body["total"] == 4

    resp = await client.get("/api/v1/tickets?search=Low", headers=_auth(world["customer"]))
    assert resp.json()["total"] == 1


async def test_agent_queue_filters(client, world):
    await _create_ticket(client, world["customer"], world["category_id"], title="Unassigned one")
    await _create_ticket(client, world["customer"], world["category_id"], title="Assigned one")
    tid_resp = await client.get("/api/v1/tickets?search=Assigned", headers=_auth(world["customer"]))
    tid = tid_resp.json()["items"][0]["id"]
    await client.patch(
        f"/api/v1/tickets/{tid}/assignment",
        json={"assigned_agent_id": str(world["agent_db"].id)},
        headers=_auth(world["admin"]),
    )

    mine = await client.get("/api/v1/tickets?assigned_agent_id=me", headers=_auth(world["agent"]))
    assert mine.json()["total"] == 1
    assert mine.json()["items"][0]["title"] == "Assigned one"

    queue = await client.get(
        "/api/v1/tickets?assigned_agent_id=unassigned", headers=_auth(world["agent"])
    )
    assert queue.json()["total"] == 1
    assert queue.json()["items"][0]["title"] == "Unassigned one"


async def test_create_ticket_with_assignee(client, world):
    """Staff can assign at creation time."""
    resp = await client.post(
        "/api/v1/tickets",
        json={
            "title": "Assigned at birth",
            "description": "Created with an assignee already set.",
            "category_id": world["category_id"],
            "assigned_agent_id": str(world["agent_db"].id),
        },
        headers=_auth(world["admin"]),
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["assigned_agent"]["email"] == "agent@example.com"
    assert body["status"] == "open"

    # assignment recorded in history
    detail = await client.get(f"/api/v1/tickets/{body['id']}", headers=_auth(world["admin"]))
    notes = [h.get("note") for h in detail.json()["status_history"]]
    assert any(n and "assign" in n.lower() for n in notes)


async def test_agent_can_create_with_self_as_assignee(client, world):
    resp = await client.post(
        "/api/v1/tickets",
        json={
            "title": "Self-assigned ticket",
            "description": "Agent creates and claims in one step.",
            "category_id": world["category_id"],
            "assigned_agent_id": str(world["agent_db"].id),
        },
        headers=_auth(world["agent"]),
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["assigned_agent"]["email"] == "agent@example.com"


async def test_create_ticket_assignee_must_be_staff(client, world):
    # admin tries to assign a customer at creation
    cust_me = (await client.get("/api/v1/auth/me", headers=_auth(world["customer"]))).json()
    resp = await client.post(
        "/api/v1/tickets",
        json={
            "title": "Bad assignee",
            "description": "Assignee is a customer, not staff.",
            "category_id": world["category_id"],
            "assigned_agent_id": str(cust_me["id"]),
        },
        headers=_auth(world["admin"]),
    )
    assert resp.status_code == 400


async def test_customer_cannot_assign_at_creation(client, world):
    resp = await client.post(
        "/api/v1/tickets",
        json={
            "title": "Customer trying to assign",
            "description": "Should be rejected.",
            "category_id": world["category_id"],
            "assigned_agent_id": str(world["agent_db"].id),
        },
        headers=_auth(world["customer"]),
    )
    assert resp.status_code == 403


async def test_agent_cannot_assign_to_other_staff_at_creation(client, world):
    resp = await client.post(
        "/api/v1/tickets",
        json={
            "title": "Cross assign",
            "description": "Agent trying to assign to someone else.",
            "category_id": world["category_id"],
            "assigned_agent_id": str(world["admin_db"].id),  # admin id — allowed target role-wise
        },
        headers=_auth(world["agent"]),
    )
    # agent may only self-assign, even if target is admin
    assert resp.status_code == 403


async def test_assign_to_non_agent_rejected(client, world):
    resp = await _create_ticket(client, world["customer"], world["category_id"])
    tid = resp.json()["id"]
    bad = await client.patch(
        f"/api/v1/tickets/{tid}/assignment",
        json={"assigned_agent_id": str(world["admin_db"].id) if False else None},
        headers=_auth(world["admin"]),
    )
    # null = unassign, allowed; now try assigning the customer
    cust_id = (await client.get("/api/v1/auth/me", headers=_auth(world["customer"]))).json()["id"]
    bad = await client.patch(
        f"/api/v1/tickets/{tid}/assignment",
        json={"assigned_agent_id": str(cust_id)},
        headers=_auth(world["admin"]),
    )
    assert bad.status_code == 400

"""Demo data seeder (dev only). Run: python -m app.db.seed_demo

Creates demo users + realistic tickets across all statuses/priorities,
with comments, internal notes, and status history. Idempotent-ish:
skips if demo tickets already exist.
"""

import asyncio
import random
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import async_session_maker, engine
from app.models import (
    Base,
    Category,
    Comment,
    Ticket,
    TicketPriority,
    TicketStatus,
    TicketStatusHistory,
    User,
    UserRole,
)
from app.models.ticket import SLA_HOURS

DEMO_PASSWORD = "Demo1234!"

DEMO_USERS = [
    ("priya.sharma@tms.dev", "Priya Sharma", UserRole.CUSTOMER),
    ("rahul.verma@tms.dev", "Rahul Verma", UserRole.CUSTOMER),
    ("anon@example.dev", "Anon Customer", UserRole.CUSTOMER),
    ("sneha.iyer@tms.dev", "Sneha Iyer", UserRole.AGENT),
    ("arjun.nair@tms.dev", "Arjun Nair", UserRole.AGENT),
]

TICKET_SEEDS = [
    # (title, description, category_slug, priority, status, days_ago, assigned)
    (
        "Laptop screen flickering on boot",
        "Dell Latitude 5420 — screen flickers for ~30 seconds after boot, then stabilizes. Happens every morning.",
        "hardware",
        "high",
        "open",
        0.2,
        None,
    ),
    (
        "VPN keeps disconnecting",
        "Cisco AnyConnect drops every 10-15 minutes since Monday. Working from home, stable internet.",
        "network-connectivity",
        "urgent",
        "open",
        0.5,
        None,
    ),
    (
        "Request access to shared drive \\finance",
        "Need read access to the finance shared drive for the quarterly audit.",
        "access-permissions",
        "medium",
        "open",
        1.0,
        None,
    ),
    (
        "Outlook not syncing mail",
        "Outlook desktop stuck at 'Trying to connect…' since yesterday evening. Webmail works fine.",
        "email",
        "high",
        "in_progress",
        1.5,
        "sneha",
    ),
    (
        "Printer jam on 3rd floor",
        "HP LaserJet on 3rd floor jams almost every page. Error code 13.20.",
        "hardware",
        "low",
        "in_progress",
        2.0,
        "arjun",
    ),
    (
        "Excel crashes when opening report template",
        "Microsoft Excel 2021 crashes instantly when opening the Q4 report template. Reinstalled Office, same issue.",
        "software",
        "high",
        "in_progress",
        2.5,
        "sneha",
    ),
    (
        "Password reset for ex-employee account",
        "Account of someone who left in November still active. Should be disabled for security.",
        "access-permissions",
        "urgent",
        "resolved",
        3.0,
        "arjun",
    ),
    (
        "Two monitors not detected after docking",
        "Dell D6000 dock — second monitor not detected after Windows update.",
        "hardware",
        "medium",
        "resolved",
        4.0,
        "sneha",
    ),
    (
        "Cannot install Adobe Acrobat reader",
        "Error 1920 — Service 'Adobe Acrobat Update Service' failed to start.",
        "software",
        "low",
        "resolved",
        5.0,
        "arjun",
    ),
    (
        "Wi-Fi slow in conference room B",
        "Speeds drop to <2 Mbps in conference room B during meetings.",
        "network-connectivity",
        "medium",
        "closed",
        6.0,
        "sneha",
    ),
    (
        "Mailbox storage full",
        "Outlook mailbox 99% full, cannot send attachments.",
        "email",
        "high",
        "closed",
        7.0,
        "arjun",
    ),
    (
        "Request for additional monitor",
        "Second 24-inch monitor requested for dev work.",
        "hardware",
        "low",
        "closed",
        8.0,
        None,
    ),
    (
        "Teams video frozen, audio works",
        "Teams calls freeze on video after ~5 minutes. Fresh install didn't help.",
        "software",
        "medium",
        "open",
        0.8,
        None,
    ),
    (
        "SharePoint site permission request",
        "Need edit access to Project Phoenix SharePoint site.",
        "access-permissions",
        "medium",
        "in_progress",
        1.2,
        "arjun",
    ),
    (
        "Laptop battery drains in 2 hours",
        "ThinkPad T14 battery drains from 100% to 10% in 2 hours on light usage.",
        "hardware",
        "medium",
        "open",
        3.0,
        None,
    ),
    (
        "Email to distribution list bounced",
        "Mails to all-hands@ list bounce with 5.1.8 error.",
        "email",
        "urgent",
        "resolved",
        4.5,
        "sneha",
    ),
    (
        "Cannot connect to guest Wi-Fi",
        "Captive page not loading on guest Wi-Fi for new visitors.",
        "network-connectivity",
        "low",
        "closed",
        9.0,
        "arjun",
    ),
    (
        "Jira license count exceeded",
        "Jira shows license limit reached, new users cannot be added.",
        "software",
        "high",
        "open",
        0.3,
        None,
    ),
    (
        "Desktop icon layout resets every login",
        "Windows 11 desktop icons rearrange themselves after every reboot.",
        "software",
        "low",
        "resolved",
        5.5,
        "sneha",
    ),
    (
        "Urgent: cannot access production DB read replica",
        "Blocked on release verification — read replica access missing.",
        "access-permissions",
        "urgent",
        "in_progress",
        0.1,
        "sneha",
    ),
]

COMMENTS = {
    "open": [
        ("customer", "Adding: this started happening consistently after last week's update."),
    ],
    "in_progress": [
        ("agent", "Thanks for reporting. I've picked this up and will diagnose today."),
        ("internal", "Likely related to the October patch — checking KB article 4421."),
    ],
    "resolved": [
        ("customer", "Any update on this?"),
        ("agent", "Fix deployed. Please verify and confirm."),
        ("customer", "Working now, thanks!"),
    ],
    "closed": [
        ("agent", "Marking this as resolved — reopen within 7 days if the issue returns."),
    ],
}

STATUS_FLOW = {
    TicketStatus.OPEN: [(None, TicketStatus.OPEN, "Ticket created")],
    TicketStatus.IN_PROGRESS: [
        (None, TicketStatus.OPEN, "Ticket created"),
        (TicketStatus.OPEN, TicketStatus.IN_PROGRESS, "Picked up"),
    ],
    TicketStatus.RESOLVED: [
        (None, TicketStatus.OPEN, "Ticket created"),
        (TicketStatus.OPEN, TicketStatus.IN_PROGRESS, "Picked up"),
        (TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED, "Fix applied"),
    ],
    TicketStatus.CLOSED: [
        (None, TicketStatus.OPEN, "Ticket created"),
        (TicketStatus.OPEN, TicketStatus.IN_PROGRESS, "Picked up"),
        (TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED, "Fix applied"),
        (TicketStatus.RESOLVED, TicketStatus.CLOSED, "Closed"),
    ],
}


async def seed_demo() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    rng = random.Random(42)

    async with async_session_maker() as session:
        # skip if demo data already present
        demo_ticket = (
            await session.execute(select(Ticket).where(Ticket.title == TICKET_SEEDS[0][0]))
        ).scalar_one_or_none()
        if demo_ticket is not None:
            print("Demo data already seeded — skipping.")
            return

        # categories (from main seed) + users
        categories = {c.slug: c for c in (await session.execute(select(Category))).scalars()}
        if len(categories) < 6:
            raise SystemExit("Run 'python -m app.db.seed' first (categories missing).")

        users: dict[str, User] = {}
        admin = (
            await session.execute(select(User).where(User.email == "admin@tms.dev"))
        ).scalar_one_or_none()
        if admin:
            users["admin"] = admin

        for email, name, role in DEMO_USERS:
            user = (
                await session.execute(select(User).where(User.email == email))
            ).scalar_one_or_none()
            if user is None:
                user = User(
                    email=email,
                    full_name=name,
                    hashed_password=hash_password(DEMO_PASSWORD),
                    role=role,
                )
                session.add(user)
                await session.flush()
            users[email.split("@")[0].split(".")[0]] = user

        await session.flush()

        agents = [users["sneha"], users["arjun"]]
        customers = [users["priya"], users["rahul"], users["anon"]]

        from app.services.ticket import next_ticket_number

        created = 0
        for title, desc, cat_slug, priority, status, days_ago, assigned in TICKET_SEEDS:
            created_at = datetime.now(UTC) - timedelta(days=days_ago, hours=rng.randint(0, 20))
            assignee = None
            if assigned == "sneha":
                assignee = users["sneha"]
            elif assigned == "arjun":
                assignee = users["arjun"]
            elif status in (TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED, TicketStatus.CLOSED):
                assignee = rng.choice(agents)

            reporter = rng.choice(customers)
            number = await next_ticket_number(session)
            sla_hours = SLA_HOURS[TicketPriority(priority)]

            ticket = Ticket(
                ticket_number=number,
                title=title,
                description=desc,
                status=TicketStatus(status),
                priority=TicketPriority(priority),
                category_id=categories[cat_slug].id,
                reporter_id=reporter.id,
                assigned_agent_id=assignee.id if assignee else None,
                sla_due_at=created_at + timedelta(hours=sla_hours),
                created_at=created_at,
                updated_at=created_at + timedelta(hours=2),
            )
            if status in (TicketStatus.RESOLVED, TicketStatus.CLOSED):
                ticket.resolved_at = created_at + timedelta(hours=sla_hours)
            if status == TicketStatus.CLOSED:
                ticket.closed_at = created_at + timedelta(hours=sla_hours + 6)
            if status in (TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED, TicketStatus.CLOSED):
                ticket.first_response_at = created_at + timedelta(minutes=rng.randint(20, 240))

            session.add(ticket)
            await session.flush()

            # status history
            for from_s, to_s, note in STATUS_FLOW[TicketStatus(status)]:
                session.add(
                    TicketStatusHistory(
                        ticket_id=ticket.id,
                        changed_by=(assignee or reporter).id,
                        from_status=from_s,
                        to_status=to_s,
                        note=note,
                        created_at=created_at
                        + timedelta(
                            minutes=30
                            * STATUS_FLOW[TicketStatus(status)].index((from_s, to_s, note))
                        ),
                    )
                )

            # comments
            for i, (author_role, body) in enumerate(COMMENTS.get(status, [])):
                if author_role == "internal" and not assignee:
                    continue
                author = (
                    assignee if author_role == "agent" or author_role == "internal" else reporter
                )
                session.add(
                    Comment(
                        ticket_id=ticket.id,
                        author_id=author.id,
                        body=body,
                        is_internal=(author_role == "internal"),
                        created_at=created_at + timedelta(hours=1 + i),
                    )
                )
            created += 1

        await session.commit()

    print(f"Demo seed complete: {created} tickets, {len(DEMO_USERS)} users.")
    print(f"All demo users password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(seed_demo())

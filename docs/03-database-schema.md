# 03 — Database Schema (PostgreSQL)

## 1. Conventions

- Table names: **snake_case, plural** (`users`, `tickets`, `categories`)
- Primary keys: `id` — **UUID** (default `gen_random_uuid()`, i.e. `pgcrypto`/pg16 built-in)
- Timestamps: `created_at`, `updated_at` — `timestamptz`, UTC mein store karo
  (SQLAlchemy: `server_default=func.now()`, update par `onupdate`)
- Enums: PostgreSQL **native ENUM types** (`ticket_status`, `ticket_priority`, `user_role`)
- Soft-delete: `users` par `is_active` flag (hard delete nahi); tickets hard-delete nahi honge

---

## 2. ERD (text form)

```
users ──────< tickets >────── categories
  │              │
  │              ├──< comments >──── users (author)
  │              │
  ├──< ticket_assignees (history)
  ├──< ticket_status_history
  ├──< notifications
  └──< audit_logs
```

- `users` 1—N `tickets` (reporter/creator)
- `tickets` N—1 `categories`
- `tickets` N—1 `users` (assigned_agent, nullable)
- `tickets` 1—N `comments`
- `users` 1—N `notifications`

---

## 3. Tables

### 3.1 `users`

| Column | Type | Constraints / Notes |
|--------|------|---------------------|
| id | uuid | PK |
| email | varchar(255) | UNIQUE, NOT NULL, indexed |
| full_name | varchar(120) | NOT NULL |
| hashed_password | varchar(255) | NOT NULL |
| role | user_role (enum) | NOT NULL, default `customer` |
| is_active | boolean | NOT NULL, default true |
| avatar_color | varchar(7) | optional UI flair, e.g. `#3b82f6` |
| created_at | timestamptz | server_default now() |
| updated_at | timestamptz | server_default now() |

```sql
CREATE TYPE user_role AS ENUM ('admin', 'agent', 'customer');
```

### 3.2 `categories`

| Column | Type | Notes |
|--------|------|-------|
| id | uuid | PK |
| name | varchar(80) | UNIQUE, NOT NULL |
| slug | varchar(80) | UNIQUE, NOT NULL (e.g. `hardware`) |
| description | text | nullable |
| is_active | boolean | default true |
| created_at | timestamptz | |

**Seed data:** Hardware, Software, Network & Connectivity, Access & Permissions, Email, Other.

### 3.3 `tickets`

| Column | Type | Constraints / Notes |
|--------|------|---------------------|
| id | uuid | PK |
| ticket_number | varchar(20) | UNIQUE, human-friendly ref: `TMS-000001` (sequence se generate) |
| title | varchar(200) | NOT NULL |
| description | text | NOT NULL |
| status | ticket_status | NOT NULL, default `open` |
| priority | ticket_priority | NOT NULL, default `medium` |
| category_id | uuid | FK → categories.id, NOT NULL |
| reporter_id | uuid | FK → users.id, NOT NULL (creator/customer) |
| assigned_agent_id | uuid | FK → users.id, NULLABLE |
| sla_due_at | timestamptz | nullable; create par priority ke hisaab se set |
| resolved_at | timestamptz | nullable |
| closed_at | timestamptz | nullable |
| first_response_at | timestamptz | nullable (pehla agent comment) — Phase 2 metric |
| ai_category_suggestion | varchar(80) | nullable — **Phase 3 placeholder** |
| ai_priority_suggestion | varchar(20) | nullable — **Phase 3 placeholder** |
| created_at | timestamptz | |
| updated_at | timestamptz | |

```sql
CREATE TYPE ticket_status AS ENUM ('open', 'in_progress', 'resolved', 'closed');
CREATE TYPE ticket_priority AS ENUM ('low', 'medium', 'high', 'urgent');
```

**Indexes:**
```sql
CREATE INDEX idx_tickets_status ON tickets(status);
CREATE INDEX idx_tickets_priority ON tickets(priority);
CREATE INDEX idx_tickets_assigned_agent ON tickets(assigned_agent_id);
CREATE INDEX idx_tickets_reporter ON tickets(reporter_id);
CREATE INDEX idx_tickets_category ON tickets(category_id);
CREATE INDEX idx_tickets_created_at ON tickets(created_at DESC);
-- full-text search (Phase 2):
-- CREATE INDEX idx_tickets_search ON tickets USING gin(to_tsvector('english', title || ' ' || description));
```

### 3.4 `comments`

| Column | Type | Notes |
|--------|------|-------|
| id | uuid | PK |
| ticket_id | uuid | FK → tickets.id, NOT NULL, indexed |
| author_id | uuid | FK → users.id, NOT NULL |
| body | text | NOT NULL |
| is_internal | boolean | default false — internal notes (agent/admin only), customers ko nahi dikhti |
| created_at | timestamptz | |

Note: comments **immutable-ish** hain (edit soft-restrict: sirf apna comment 15 min tak edit).

### 3.5 `ticket_status_history`

Status/assignment changes ka log (audit trail ka ticket-specific hissa):

| Column | Type | Notes |
|--------|------|-------|
| id | uuid | PK |
| ticket_id | uuid | FK → tickets, indexed |
| changed_by | uuid | FK → users, nullable (system ke liye null) |
| from_status | ticket_status | nullable (create par null) |
| to_status | ticket_status | nullable |
| from_assignee | uuid | nullable |
| to_assignee | uuid | nullable |
| note | varchar(500) | optional reason |
| created_at | timestamptz | |

### 3.6 `notifications`

| Column | Type | Notes |
|--------|------|-------|
| id | uuid | PK |
| user_id | uuid | FK → users, NOT NULL, indexed |
| type | varchar(50) | e.g. `ticket_assigned`, `status_changed`, `new_comment` |
| title | varchar(200) | |
| body | text | |
| ticket_id | uuid | FK → tickets, nullable (link ke liye) |
| is_read | boolean | default false |
| created_at | timestamptz | |

### 3.7 `audit_logs` (Phase 2)

| Column | Type | Notes |
|--------|------|-------|
| id | uuid | PK |
| user_id | uuid | FK → users, nullable |
| action | varchar(100) | e.g. `ticket.status_changed`, `user.role_updated` |
| entity_type | varchar(50) | `ticket`, `user`, `category` |
| entity_id | uuid | |
| before | jsonb | nullable |
| after | jsonb | nullable |
| ip_address | varchar(45) | nullable |
| created_at | timestamptz | indexed |

---

## 4. `ticket_number` Generation

Sequence-based, race-condition safe:

```sql
CREATE SEQUENCE ticket_number_seq START 1;
```

Insert ke time: `TMS-` + `lpad(nextval('ticket_number_seq')::text, 6, '0')`.
SQLAlchemy mein ek DB-level default ya service-layer helper use karo; unique constraint
guarantee karega.

---

## 5. SQLAlchemy Notes

- Use **SQLAlchemy 2.0 style**: `Mapped[...]` + `mapped_column(...)`.
- Relationships: `relationship()` with `lazy="selectin"` jahan zaroori (list endpoints mein
  N+1 se bachne ke liye); async context mein lazy loads avoid karo.
- `updated_at`: `onupdate=func.now()` (server-side) ya Python-side trigger — consistent rakho.
- Enums: `sqlalchemy.Enum(UserRole, name="user_role", native_enum=True)` taaki PG native enum use ho.

```python
# app/models/ticket.py (skeleton example)
class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    ticket_number: Mapped[str] = mapped_column(String(20), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[TicketStatus] = mapped_column(
        Enum(TicketStatus, name="ticket_status", native_enum=True), default=TicketStatus.OPEN
    )
    priority: Mapped[TicketPriority] = mapped_column(
        Enum(TicketPriority, name="ticket_priority", native_enum=True),
        default=TicketPriority.MEDIUM,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("categories.id"))
    reporter_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    assigned_agent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    sla_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # ... baaki fields
```

---

## 6. Migrations (Alembic)

- `alembic init alembic` — `env.py` mein async engine configure karo (`run_async_migrations`).
- Pehli migration: enums + tables + sequences + indexes.
- Rule: **hand-written migrations review karke commit karo**; auto-gen ke baad hamesha diff padho.
- Rollback strategy: har migration mein `downgrade()` valid ho.

---

## 7. Seed / Bootstrap Data

`backend/app/db/seed.py` ya Alembic data migration ke through (prefer: idempotent seed script):

1. **Admin user**: `admin@tms.dev` / password from env (`SEED_ADMIN_PASSWORD`) — role `admin`.
2. **Demo agent**: `agent@tms.dev`, **demo customer**: `customer@tms.dev` (Phase 2 demo ke liye).

Note: `.local` TLD email-validator reject karta hai, isliye demo domain `tms.dev` hai.
3. **Categories**: Hardware, Software, Network & Connectivity, Access & Permissions, Email, Other.

Seed script idempotent ho (duplicate na banaye — `ON CONFLICT DO NOTHING` style).
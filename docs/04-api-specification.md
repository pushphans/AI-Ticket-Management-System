# 04 — API Specification

Base URL (dev): `http://localhost:8000/api/v1`
Format: JSON. Auth: `Authorization: Bearer <access_token>` jab tak na likha ho.

## 1. Conventions

### Error Response (sab errors ek hi shape mein)

```json
{
  "detail": "Invalid status transition from 'closed' to 'in_progress'",
  "code": "invalid_state_transition",
  "errors": null
}
```

- `errors` field sirf validation errors (422) mein populated: `[{ "field": "title", "message": "..." }]`

### Pagination

Request query params: `page` (default 1), `page_size` (default 20, max 100).

Response wrapper:

```json
{
  "items": [],
  "total": 142,
  "page": 1,
  "page_size": 20,
  "pages": 8
}
```

### ID Format
UUID v4 strings.

### Timestamps
ISO 8601 UTC: `2026-12-20T10:30:00Z`.

---

## 2. Auth — `/auth`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/register` | Public | Customer self-signup |
| POST | `/auth/login` | Public | Login, tokens return |
| POST | `/auth/refresh` | Public (refresh token body mein) | Naya access token |
| GET | `/auth/me` | User | Current user profile |
| POST | `/auth/change-password` | User | Apna password change |

### POST `/auth/register`

```json
// Request
{ "email": "user@example.com", "full_name": "Test User", "password": "Secret123!" }
// Response 201: UserRead + tokens (auto-login after register)
```

Rules: email unique (409 otherwise). Sirf `customer` role se register ho sakta hai —
agent/admin accounts **admin banata hai** (`/users`).

### POST `/auth/login`

```json
// Request
{ "email": "user@example.com", "password": "Secret123!" }
// Response 200
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "user": { "id": "...", "email": "...", "full_name": "...", "role": "customer" }
}
```

- 401 on bad credentials (same message for both — enumeration se bacho).
- Disabled user (`is_active=false`) → 403 `user_disabled`.

### Tokens
- Access: 30 min, claims: `sub` (user id), `role`, `exp`, `type: "access"`.
- Refresh: 7 days, `type: "refresh"`. Secret + expiry env se (`SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`).
- Phase 2 stretch: refresh token rotation + blacklist table.

---

## 3. Users — `/users` (Admin only unless noted)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/users` | Admin | List users (filters: `role`, `is_active`, `search`) |
| POST | `/users` | Admin | Create agent/admin user |
| GET | `/users/{id}` | Admin | User detail (+ ticket counts) |
| PATCH | `/users/{id}` | Admin | Update role / is_active / full_name |
| GET | `/agents` | Agent, Admin | Lightweight list of agents (assignment dropdown ke liye) |

### PATCH `/users/{id}` body (partial)

```json
{ "role": "agent", "is_active": false, "full_name": "New Name" }
```

Rules:
- Khud ko disable/demote nahi kar sakte (400 `cannot_modify_self`).
- Last admin ka role change/disable nahi ho sakta (400 `last_admin_protection`).

### GET `/agents` response

```json
{ "items": [{ "id": "...", "full_name": "...", "email": "...", "open_ticket_count": 4 }] }
```

---

## 4. Tickets — `/tickets`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/tickets` | Any | Create ticket (reporter = current user) |
| GET | `/tickets` | Any (scoped) | List with filters (role-based scoping) |
| GET | `/tickets/{id}` | Any (scoped) | Ticket detail + category, reporter, assignee |
| PATCH | `/tickets/{id}` | Agent, Admin | Update title/description/priority/category |
| PATCH | `/tickets/{id}/status` | Per rules | Status transition |
| PATCH | `/tickets/{id}/assignment` | Agent, Admin | Assign / unassign / self-claim |
| DELETE | `/tickets/{id}` | Admin | Soft-close + delete (Phase 2: sirf admin, hard delete allowed) |

### GET `/tickets` — Filters & Scoping

Query params: `status`, `priority`, `category_id`, `assigned_agent_id` (special value `me`),
`reporter_id`, `search` (title/description ILIKE), `is_overdue` (bool),
`sort` (default `-created_at`; options: `created_at`, `priority`, `sla_due_at`, `updated_at`),
`page`, `page_size`.

**Scoping (backend enforce karega):**
- Customer: `reporter_id == self` forced; `403` agar kisi aur ka ticket maanga.
- Agent: apne assigned (`assigned_agent_id=me`), ya unassigned queue (`assigned_agent_id=unassigned`), ya sab dekh sakta hai read-only? → **Decision: agent sab tickets dekh sakta hai, par mutate sirf assigned/unassigned par.** (Docs mein isse "view-all, mutate-scoped" kaho.)
- Admin: sab.

### POST `/tickets`

```json
// Request
{
  "title": "Laptop ki screen toot gayi",
  "description": "Dell Latitude 5420, screen me crack hai...",
  "category_id": "uuid-of-hardware",
  "priority": "high"          // optional, default medium
}
// Response 201: TicketRead with ticket_number "TMS-000007", status "open", sla_due_at set
```

Note: Agent bhi ticket create kar sakta hai (reporter ban jata hai).

### PATCH `/tickets/{id}/status`

```json
// Request
{ "status": "in_progress", "note": "Starting diagnosis" }   // note optional
// Response 200: updated TicketRead
// Errors: 409 invalid_state_transition, 403 not_assigned (agent non-assigned ticket pe)
```

Side effects (service layer mein):
- `in_progress` par `assigned_agent_id` set hona chahiye warna auto-claim (agent ke liye).
- `resolved` par `resolved_at = now()`; `closed` par `closed_at = now()`.
- Har transition `ticket_status_history` + `notifications` create karega.

### PATCH `/tickets/{id}/assignment`

```json
// Request
{ "assigned_agent_id": "uuid" }        // assign karo
{ "assigned_agent_id": null }          // unassign
// Response 200: TicketRead
```

Rules:
- Assign sirf admin/agent; target user `role IN (agent, admin)` hona chahiye (400).
- Agent sirf khud ko assign/claim kar sakta hai (`self-claim`), doosre ko nahi (403).
- Assignment par notification → assignee ko.

### TicketRead shape (example)

```json
{
  "id": "uuid",
  "ticket_number": "TMS-000007",
  "title": "Laptop ki screen toot gayi",
  "description": "...",
  "status": "in_progress",
  "priority": "high",
  "category": { "id": "uuid", "name": "Hardware", "slug": "hardware" },
  "reporter": { "id": "uuid", "full_name": "...", "email": "..." },
  "assigned_agent": { "id": "uuid", "full_name": "..." } | null,
  "sla_due_at": "2026-12-21T10:30:00Z",
  "is_overdue": false,
  "comment_count": 3,
  "created_at": "...", "updated_at": "...",
  "resolved_at": null, "closed_at": null
}
```

---

## 5. Comments — `/tickets/{ticket_id}/comments`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/tickets/{tid}/comments` | Reporter, assigned agent, admin | Comment add |
| GET | `/tickets/{tid}/comments` | Scoped (ticket access wala) | List (internal notes filtered for customers) |
| PATCH | `/comments/{id}` | Author (15 min window) | Edit body |
| DELETE | `/comments/{id}` | Author ya Admin | Delete |

### POST body

```json
{ "body": "Issue diagnose ho gaya, part order kiya hai.", "is_internal": false }
```

- `is_internal: true` sirf agent/admin set kar sakte hain; customer ke requests par ignore/400.
- Agent ka pehla non-internal comment → `first_response_at` set (agar null ho).
- Comment par notification → reporter + assigned agent (jo comment nahi kiya).
- Closed ticket par comment: customer ka comment ticket ko **reopen** kar dega
  (CLOSED → OPEN auto transition, status history + notification ke saath). Agent/admin
  comment closed ticket par nahi.

---

## 6. Categories — `/categories`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/categories` | Any authenticated | List active categories |
| POST | `/categories` | Admin | Create category |
| PATCH | `/categories/{id}` | Admin | Rename / deactivate |

Ticket delete nahi honga jab tak us category mein tickets hon — deactivate (`is_active=false`) use karo.

---

## 7. Notifications — `/notifications`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/notifications` | User | Apni notifications (filter: `is_read`, pagination) |
| GET | `/notifications/unread-count` | User | `{ "count": 3 }` (polling ke liye — Phase 2: WebSocket) |
| PATCH | `/notifications/{id}/read` | Owner | Mark one read |
| PATCH | `/notifications/read-all` | User | Mark all read |

---

## 8. Dashboard / Analytics — `/dashboard` (Phase 2)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/dashboard/admin` | Admin | Totals: open/in_progress/resolved/closed counts, avg resolution time, by-category, by-priority, agent workload |
| GET | `/dashboard/agent` | Agent | My open/in-progress counts, overdue count, today's updates |
| GET | `/dashboard/customer` | Customer | My tickets by status |

Response shapes implementation ke time finalize honge; charts ke liye pre-aggregated counts
dena (frontend par chart library: **Recharts**).

---

## 8.1 Rate Limiting (implemented)

Per-IP, per-endpoint sliding-window limits (in-memory limiter, `app/core/rate_limit.py`):

| Endpoint | Limit |
|----------|-------|
| `POST /auth/register` | 5/minute |
| `POST /auth/login` | 10/minute |
| `POST /auth/refresh` | 30/minute |
| `POST /auth/change-password` | 10/minute |

Limit exceed → **429** with `Retry-After` header and body `{"code": "rate_limited", ...}`.
Other endpoints abhi unlimited hain (zaroorat ho to add karenge).

---

## 9. Health & Meta

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/health` | Public | `{ "status": "ok", "db": "ok" }` |
| GET | `/docs` | Public | Swagger UI (FastAPI auto) |

---

## 10. Status Codes Summary

| Code | Kab |
|------|-----|
| 200 | Success (GET, PATCH, POST non-create) |
| 201 | Created (register, ticket, comment, category) |
| 400 | Bad domain request (self-modify, invalid assignee, last admin) |
| 401 | Missing/invalid/expired token |
| 403 | Authenticated but not allowed (RBAC, scoping) |
| 404 | Not found (ya scoped user ke liye "exists but hidden" — enumeration se bacho) |
| 409 | Conflict (duplicate email, invalid state transition) |
| 422 | Pydantic validation errors |
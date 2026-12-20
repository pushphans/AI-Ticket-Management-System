# 02 — Architecture

## 1. High-Level Architecture

```
┌─────────────────────┐         HTTP/JSON          ┌──────────────────────┐
│  React SPA          │  ───────────────────────►  │  FastAPI Backend     │
│  (Vite, TS,         │   Axios + JWT Bearer       │  (async, Pydantic)   │
│  shadcn/ui)         │  ◄───────────────────────  │                      │
└─────────────────────┘                            └──────────┬───────────┘
                                                              │ SQLAlchemy async
                                                              │ (asyncpg driver)
                                                              ▼
                                                   ┌──────────────────────┐
                                                   │  PostgreSQL 16       │
                                                   │  (local / Docker)    │
                                                   └──────────────────────┘

                    Phase 3 (future):
                                                   ┌──────────────────────┐
                                                   │  AI Agent Service    │
                                                   │  (LLM integration)   │
                                                   └──────────────────────┘
```

**Key decisions:**
- Monorepo: backend + frontend ek hi repo mein.
- Backend **fully async**: FastAPI async endpoints + SQLAlchemy async engine (asyncpg).
- Frontend backend se **CORS** ke through communicate karta hai (dev mein Vite proxy use kar sakte hain).
- AI agent abhi nahi — lekin `backend/app/services/` layer aisa design karo ki AI service
  easily plug ho jaye (dependency injection style).

---

## 2. Backend Architecture

### Pattern: Layered (Router → Service → Repository/Model)

```
HTTP Request
    │
    ▼
Routers (app/api/v1/)        ← thin: validation, auth deps, HTTP concerns
    │
    ▼
Services (app/services/)     ← business logic: workflow rules, SLA calc, notifications
    │
    ▼
Models / CRUD (app/models/, app/crud/)  ← SQLAlchemy models + DB queries
    │
    ▼
PostgreSQL
```

### Rules
1. **Routers** mein koi business logic nahi — sirf request parsing, service call, response model.
2. **Services** mein koi HTTP knowledge nahi (`HTTPException` avoid; custom domain exceptions raise karo jo ek exception handler convert kare).
3. **CRUD functions** reusable DB access; complex queries services mein build ho sakti hain.
4. Har mutating operation ek **DB transaction** mein rahe (service function transaction commit kare).

### Custom Exception Pattern

```python
# app/core/exceptions.py
class DomainError(Exception): ...
class InvalidStateTransition(DomainError): ...
class NotAllowed(DomainError): ...          # RBAC violation
class NotFound(DomainError): ...
class Conflict(DomainError): ...            # e.g. duplicate email

# app/main.py mein register karo:
# DomainError subclasses → appropriate HTTP status codes (400/403/404/409)
```

---

## 3. Backend Folder Structure

```
backend/
├── alembic/                     # DB migrations
│   └── versions/
├── alembic.ini
├── app/
│   ├── main.py                  # FastAPI app factory, CORS, exception handlers, routers
│   ├── core/
│   │   ├── config.py            # Pydantic Settings (env vars)
│   │   ├── security.py          # password hashing, JWT create/decode
│   │   ├── deps.py              # get_db, get_current_user, require_roles(...)
│   │   └── exceptions.py        # domain exceptions
│   ├── db/
│   │   ├── base.py              # DeclarativeBase
│   │   └── session.py           # async engine + async_session_maker
│   ├── models/                  # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── ticket.py
│   │   ├── comment.py
│   │   ├── category.py
│   │   ├── notification.py
│   │   └── audit_log.py
│   ├── schemas/                 # Pydantic request/response models
│   │   ├── user.py
│   │   ├── token.py
│   │   ├── ticket.py
│   │   ├── comment.py
│   │   ├── category.py
│   │   ├── notification.py
│   │   └── common.py            # Pagination meta, error body
│   ├── crud/                    # DB access layer
│   │   ├── user.py
│   │   ├── ticket.py
│   │   ├── comment.py
│   │   ├── category.py
│   │   └── notification.py
│   ├── services/
│   │   ├── auth.py              # register/login/refresh logic
│   │   ├── ticket.py            # workflow transitions, SLA, assignment
│   │   ├── comment.py
│   │   ├── notification.py
│   │   └── ai/                  # Phase 3 placeholder (khali rahega abhi)
│   │       └── __init__.py
│   └── api/
│       └── v1/
│           ├── router.py        # aggregates all v1 routers
│           ├── auth.py          # /auth/*
│           ├── users.py         # /users/*
│           ├── tickets.py       # /tickets/*
│           ├── comments.py      # /tickets/{id}/comments (nested)
│           ├── categories.py    # /categories/*
│           └── notifications.py # /notifications/*
├── tests/
│   ├── conftest.py              # test DB fixtures (testcontainers ya local test DB)
│   ├── test_auth.py
│   ├── test_tickets.py
│   └── test_workflow.py
├── pyproject.toml               # deps, ruff, mypy, pytest config
├── .env.example
└── Dockerfile                   # optional, Phase 2+
```

---

## 4. Frontend Architecture

### State Strategy
| State type | Tool |
|------------|------|
| Server data (tickets, users, categories) | **TanStack Query** — cache, refetch, optimistic updates |
| Global UI state (auth/session, sidebar) | **React Context** (AuthContext) — simple, Redux ki zaroorat nahi |
| Forms | **React Hook Form + Zod** |
| URL state (filters, pagination) | **useSearchParams** — filters URL mein sync rakho (shareable views) |

### Folder Structure

```
frontend/
├── src/
│   ├── main.tsx
│   ├── App.tsx                  # Router setup + providers (QueryClientProvider, AuthProvider)
│   ├── api/
│   │   ├── client.ts            # Axios instance + interceptors (attach token, auto-refresh)
│   │   ├── auth.ts              # auth API functions
│   │   ├── tickets.ts
│   │   ├── users.ts
│   │   ├── categories.ts
│   │   └── notifications.ts
│   ├── hooks/
│   │   ├── useAuth.ts
│   │   ├── useTickets.ts        # TanStack Query hooks (useQuery/useMutation wrappers)
│   │   ├── useCategories.ts
│   │   └── useNotifications.ts
│   ├── components/
│   │   ├── ui/                  # shadcn/ui generated components
│   │   ├── layout/              # AppShell, Sidebar, Topbar, ProtectedRoute
│   │   ├── tickets/             # TicketTable, TicketCard, StatusBadge, PriorityBadge,
│   │   │                        # TicketFilters, TicketForm, CommentThread
│   │   └── dashboard/           # StatCard, Charts
│   ├── pages/
│   │   ├── auth/                # LoginPage, RegisterPage
│   │   ├── dashboard/           # DashboardPage (role-aware)
│   │   ├── tickets/             # TicketListPage, TicketDetailPage, NewTicketPage
│   │   ├── users/               # UsersPage (admin)
│   │   ├── categories/          # CategoriesPage (admin)
│   │   ├── settings/            # ProfilePage, ChangePasswordPage
│   │   └── NotFoundPage.tsx
│   ├── lib/
│   │   ├── utils.ts             # cn() etc.
│   │   └── constants.ts         # status/priority label & color maps
│   └── types/
│       └── api.ts               # TypeScript interfaces matching backend schemas
├── .env.example                 # VITE_API_BASE_URL
├── tailwind.config.ts
├── vite.config.ts               # /api → localhost:8000 proxy
└── package.json
```

### TypeScript Types
Backend Pydantic schemas aur frontend TS interfaces **1:1 mirror** hone chahiye.
(naam: `TicketStatus`, `TicketPriority`, `TicketRead`, `TicketCreate`, ...)

---

## 5. Ticket Workflow (State Machine)

```
                 ┌──────────┐
     create       │   OPEN   │◄────────────┐
    ─────────────►└────┬─────┘             │
                      │ assign / claim     │
                      ▼                    │
               ┌─────────────┐   reopen    │
               │ IN_PROGRESS │────────────►│
               └────┬────────┘             │
                    │                      │
                    ▼ resolve              │
               ┌──────────┐                │
               │ RESOLVED │────┐           │
               └────┬─────┘    │ auto-close│
                    │          │ (24h no   │
                    ▼          │  reply)   │
               ┌─────────┐     │           │
               │ CLOSED  │─────┘ (customer │
               └─────────┘      reopen if  │
                                resolved)  │
                                           │
    CLOSED ──────────── reopen ────────────┘
```

### Valid Transitions (backend mein enforce karo — `services/ticket.py`)

| From → To | Allowed roles |
|-----------|---------------|
| OPEN → IN_PROGRESS | Agent (assigned), Admin |
| OPEN → RESOLVED | Agent, Admin |
| IN_PROGRESS → RESOLVED | Agent (assigned), Admin |
| IN_PROGRESS → OPEN | Agent, Admin (un-resolve/loop back) |
| RESOLVED → CLOSED | Agent, Admin, **Customer** (apna ticket close kare) |
| CLOSED → OPEN | Customer (apna ticket), Admin |
| RESOLVED → IN_PROGRESS | Customer reopen karne par automatically |

Rules invalid transition par `409 Conflict` (ya `400`) return karein with clear message.

---

## 6. Cross-Cutting Concerns

### SLA (Phase 1 mein basic, Phase 2 mein refine)
Ticket create/upgrade par `sla_due_at` set hota hai:
- Urgent: +4 hours
- High: +8 hours
- Medium: +24 hours
- Low: +72 hours

Overdue tickets list mein highlight honge (`is_overdue` computed field).

### Audit Log (Phase 2)
Har important action ka record: `audit_logs` table (user_id, action, entity, before/after JSON, timestamp).
Ticket status change, assignment, priority change isme log honge.

### Pagination
List endpoints cursor ya offset-based: `?page=1&page_size=20` → response mein
`{ "items": [...], "total": 123, "page": 1, "page_size": 20, "pages": 7 }`.

### CORS
Dev: backend `localhost:5173` allow karega. Ya Vite proxy `/api` → `http://localhost:8000`.

---

## 7. Testing Strategy

| Layer | Tool | Focus |
|-------|------|-------|
| Backend unit | pytest | workflow transitions, SLA calc, permission checks |
| Backend API | pytest + httpx AsyncClient | endpoint contracts, auth enforcement |
| Frontend | Vitest + React Testing Library (Phase 2) | critical components |
| E2E (stretch) | Playwright (Phase 3) | login → create ticket → resolve flow |

Backend test DB: separate `tms_test` database, fixtures ke saath truncate/create strategy
(testcontainers Phase 2 mein optional).
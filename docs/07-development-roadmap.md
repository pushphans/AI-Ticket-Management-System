# 07 — Development Roadmap

Har phase ka apna "Definition of Done" hai. Ek phase complete hone ke baad hi next shuru karo —
phase ke endpoints/UI us phase ke consumers ke saath test hote hain.

> **Progress (Dec 2026):**
> - ✅ Phase 0 — scaffolding complete (backend + frontend run ho rahe hain, Alembic + seed ready)
> - ✅ Phase 1 backend — auth, users, categories, tickets, comments; TDD se likhe gaye
> - ✅ Phase 1 frontend — auth pages, AppShell, ticket list/new/detail, users page (admin);
>   production build clean
> - ✅ Phase 2 (partial) — notifications (events + bell UI + 60s polling), dashboard
>   endpoints + role-aware dashboard with Recharts, assign-at-creation feature
> - ✅ Rate limiting on `/auth/*` (custom sliding-window limiter, 429 + Retry-After)
> - ✅ Error handling hardening — backend catch-all 500 handler (internals logged, not leaked),
>   frontend GET retry with backoff (502/503/504 + network blips), React ErrorBoundary
> - **63 pytest tests green**
> - ✅ Demo data seeder: `python -m app.db.seed_demo` (20 tickets, 5 users, password `Demo1234!`)
> - ✅ **Phase 3 (selected scope) — AI agent implemented** per [docs/09](./09-ai-agent-plan.md):
>   auto-classification (background task on create), AI draft replies, ticket summarization.
>   Pluggable provider: heuristic (default, offline) / OpenAI (env-driven, graceful fallback).
>   **75 pytest tests green**
> - ⬜ Phase 2 remaining: frontend tests (Vitest+RTL+MSW), refresh rotation,
>   mobile polish pass, audit logs viewer
> - ⬜ Phase 3 deferred: smart routing, duplicate detection, accuracy metrics
> - Demo credentials: `admin@tms.dev` / `Admin123!`

---

## Phase 0 — Project Scaffolding (1–2 din)

**Goal:** dono apps local mein run ho rahe hain, DB connected, "hello" dikh raha ho.

- [ ] Monorepo structure: `backend/`, `frontend/`, `docs/`, `docker-compose.yml`
- [ ] `docker-compose.yml` mein PostgreSQL 16 (port 5432, volume persisted, db: `tms`,
      user/password: `tms`/`tms` dev defaults)
- [ ] Backend: FastAPI app factory, `/health` endpoint, Pydantic Settings, CORS
- [ ] SQLAlchemy async engine + `Base`, pehla smoke test (DB connect)
- [ ] Alembic init + async env.py
- [ ] Frontend: Vite React-TS, Tailwind, shadcn/ui init, router skeleton, `/api` proxy
- [ ] `.env.example` files (backend + frontend), `.gitignore` update
- [ ] README basic setup instructions (Section 08 doc se)
- [ ] ruff + mypy config, ESLint/Prettier config

**Done jab:** `docker compose up -d` → backend `/health` 200 → frontend `npm run dev` khulta hai.

---

## Phase 1 — Auth + Core Tickets MVP (1–1.5 hafta)

**Goal:** end-to-end ticket flow bina AI ke: register → login → create → assign → resolve → close.

### Backend
- [ ] Models: User, Category, Ticket, Comment, TicketStatusHistory (+ enums, indexes)
- [ ] Alembic initial migration + seed script (admin user + 6 categories)
- [ ] `core/security.py`: bcrypt, JWT create/decode (access + refresh, `type` claim)
- [ ] `core/deps.py`: get_db, get_current_user, require_roles, scoping helpers
- [ ] Domain exceptions + global exception handlers
- [ ] Auth endpoints: register, login, refresh, me, change-password
- [ ] Users endpoints: admin CRUD-ish (list/create/get/patch), `/agents`
- [ ] Categories endpoints: list/create/patch
- [ ] Tickets endpoints: create, list (filters+pagination+scoping), detail, patch, status
      transition (workflow rules service mein), assignment
- [ ] Comments endpoints: create, list (internal filtering), edit, delete
- [ ] `ticket_number` sequence + generation
- [ ] SLA calculation on create (priority → hours map)
- [ ] pytest: auth flow, ticket CRUD, workflow transitions (valid + invalid), RBAC enforcement

### Frontend
- [ ] API client + interceptors (token attach + refresh single-flight)
- [ ] AuthContext + login/register pages + ProtectedRoute
- [ ] AppShell (sidebar + topbar skeleton)
- [ ] TicketListPage (table, basic filters, pagination, URL sync)
- [ ] NewTicketPage (form)
- [ ] TicketDetailPage (view + status change + assign + comments)
- [ ] TanStack Query hooks for all entities
- [ ] StatusBadge/PriorityBadge, toasts, loading skeletons

**Done jab:** 3 roles se full lifecycle test ho (admin creates agent+customer, customer raises
ticket, agent works it, customer closes) — UI + API dono se. Backend tests green.

---

## Phase 2 — Polish, Notifications, Dashboard, Tests (1 hafta)

- [ ] Notifications: table + service hooks (assign/status/comment events) + bell UI
      (unread-count polling 60s) + mark read/read-all
- [ ] Dashboard endpoints + pages (Recharts charts for admin; role-aware for agent/customer)
- [ ] Full-text search upgrade (`to_tsvector` index) — optional
- [ ] Audit logs table + service (ticket events mein log karo) + admin viewer (basic)
- [ ] Refresh token rotation + (optional) revocation table
- [ ] Rate limiting on `/auth/*` (slowapi)
- [ ] `first_response_at` metric + agent dashboard stat
- [ ] Frontend: mobile responsiveness pass, empty states, error boundaries
- [ ] Frontend tests: Vitest + RTL for critical flows (MSW mocked)
- [ ] OpenAPI codegen for TS types (`openapi-typescript`) — optional stretch
- [ ] README polish: screenshots, architecture diagram, feature list (portfolio ke liye!)

**Done jab:** demo-ready: fresh clone → setup instructions follow karke pura system chalta hai
with demo data.

---

## Phase 3 — AI Agent (planning session ke baad) ⚠️

**Yeh phase abhi plan nahi hai** — implementer isse skip kare. Jab discussion ho jaye tab ye
starting points:

- **Capability scope decide karna**: auto-classification → smart routing → suggested responses
  → summarization → duplicate detection (kis order mein?)
- **LLM provider decide karna**: OpenAI / Anthropic / local (Ollama) — cost + privacy tradeoff
- **Integration pattern**:
  - Sync vs async (background task / queue) — ticket create par AI call blocking nahi hona chahiye
  - `app/services/ai/` module: classifier, router, responder services
  - Suggestions **human-in-the-loop**: AI sirf suggest kare (DB fields already ready:
    `ai_category_suggestion`, `ai_priority_suggestion`), agent/admin accept kare
- **Frontend**: ticket detail par "AI Suggestions" panel (accept/dismiss buttons), new ticket
  form par live category suggestion
- **Evaluation**: suggestions ka accuracy track karo (accepted vs overridden) — yeh portfolio
  ke liye strong point hai ("measured AI accuracy")

---

## Phase 4 — Stretch / Portfolio Extras (optional)

- [ ] WebSocket real-time notifications (FastAPI WebSockets)
- [ ] Email notifications (SMTP/background tasks)
- [ ] Docker Compose full-stack (backend + frontend + db) + deployment guide
- [ ] Playwright E2E test suite
- [ ] Seed script ke saath realistic demo dataset (50 tickets, 3 agents, history)
- [ ] CI: GitHub Actions (backend lint+test, frontend lint+build)

---

## Suggested Commit Strategy

Har task ek meaningful commit:
```
feat(backend): add JWT auth endpoints (register/login/refresh)
feat(frontend): add ticket list page with filters
test(backend): add ticket workflow transition tests
docs: update API spec for assignment endpoint
```

Phase ends par git tag: `v0.1-phase-1`, `v0.2-phase-2`, etc.
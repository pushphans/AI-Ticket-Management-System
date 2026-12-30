# Product Requirements Document (PRD) — AI Ticket Management System (AI TMS)

**Version:** 1.0  
**Status:** Active — Ready for Cloud Deployment  
**Last Updated:** December 2026  
**Repository:** `AI-Ticket-Management-System`

---

## 1. Executive Summary

**AI Ticket Management System (AI TMS)** is a full-stack **IT Helpdesk Ticket Management System** built with FastAPI, React + TypeScript, and PostgreSQL, enhanced with a pluggable, human-in-the-loop **AI Assistant** for ticket triage and resolution.

The system solves the core operational bottleneck of internal IT support teams: slow manual ticket categorization, inconsistent priority assignment, repetitive reply drafting, and poor visibility across open tickets and SLA deadlines.

- **Primary Audience:** IT helpdesk teams (Admins and Agents) and internal employees/customers submitting support requests.
- **Deployment Target:**
  - **Backend API:** Render (Python Web Service + Render PostgreSQL)
  - **Frontend SPA & Landing Page:** Netlify or Cloudflare Pages (single unified deployment so marketing/entry page and app share the same domain, design tokens, and session state)

---

## 2. Problem Statement & Goals

### Problem
Small and mid-sized IT support desks struggle with:
1. Unstructured requests arriving with missing or wrong categories and priorities.
2. Unclear ownership between unassigned queues and active agent workloads.
3. Missed SLA deadlines due to lack of automated priority-based tracking and visual alerts.
4. Repetitive manual work drafting first-response replies and reading long ticket threads.
5. Inconsistent permissions where customers risk seeing internal staff notes or modifying other users' tickets.

### Product Goals
| # | Goal | Measure of Success |
|---|------|--------------------|
| G1 | Deliver a complete, production-ready IT ticket lifecycle | Full `open → in_progress → resolved → closed` (+ customer reopen) state machine enforced server-side |
| G2 | Enforce strict role-based access control (RBAC) | Zero cross-tenant/role leaks across `customer`, `agent`, and `admin` roles; automated tests verify 401/403 paths |
| G3 | Accelerate triage with safe, human-in-the-loop AI | Non-blocking auto-classification on ticket create, on-demand draft replies, and thread summarization with deterministic heuristic fallback |
| G4 | Provide a unified, cohesive web experience | Landing page and authenticated workspace share one React SPA, one Tailwind/shadcn token system, and one Netlify/Cloudflare deployment |
| G5 | Enable frictionless cloud deployment | One-click/documented Render backend + Netlify/Cloudflare frontend setup with zero hardcoded localhost URLs |

### Non-Goals (Out of Scope for v1.0)
- Automated AI actions without staff approval (no auto-closing or auto-sending replies to customers).
- Smart agent auto-routing, duplicate ticket detection, and AI accuracy analytics dashboards (explicitly deferred to future phases).
- Multi-tenant organization billing/subscriptions.
- Real-time WebSocket push notifications (60-second polling fulfills v1.0 cleanly).
- Outbound SMTP email delivery (in-app notification bell covers v1.0).

---

## 3. Target Users & Personas

| Role | Persona | Primary Needs | Key Permissions |
|------|---------|---------------|-----------------|
| **Customer** | Internal employee / end user with an IT issue | Submit tickets quickly, track status and SLA, add replies, reopen closed tickets if unresolved | Self-register, view/comment/reopen **own tickets only**, cannot view internal notes |
| **Agent** | IT support technician | Work assigned tickets, claim from unassigned queue, draft faster replies, summarize long threads, log internal notes | View all tickets, mutate assigned/unassigned tickets, self-claim, add internal notes, use AI draft/summarize on assigned tickets |
| **Admin** | IT manager / helpdesk lead | Monitor ticket volume, SLA health, and agent workload; manage users/roles and categories; reassign any ticket | Full system access: manage users (create/role/disable with last-admin & self-modify protection), manage categories, reassign/delete tickets, view analytics dashboard |

---

## 4. Functional Requirements

### 4.1 Public Landing Page (`/`)
- **FR-01:** Serve a public-facing landing page at `/` from the **exact same frontend build** deployed on Netlify or Cloudflare Pages.
- **FR-02:** Visual design must match the authenticated application (`AI TMS`) seamlessly — same neutral zinc surface hierarchy, `Ticket` brand mark, shadcn/ui buttons/cards/badges, typography, and border radius tokens.
- **FR-03:** Present clear product value: hero with live-style interactive preview of a triaged ticket (`TMS-000142`), core workflow steps (`open → in_progress → resolved → closed`), AI copilot capabilities (auto-classification, draft reply, summarization), role-based workspace breakdown (Customer, Agent, Admin), and direct CTAs to **Sign in** (`/login`), **Create account** (`/register`), or **Open workspace** (`/dashboard` when authenticated).
- **FR-04:** Display demo environment notice / quick-start guidance without exposing production secrets.

### 4.2 Authentication & Account Management
- **FR-05:** Customer self-registration (`POST /api/v1/auth/register`) with automatic login (returns access + refresh tokens).
- **FR-06:** Login (`POST /api/v1/auth/login`) returning JWT access token (30 min, `type: "access"`) and refresh token (7 days, `type: "refresh"`). Generic 401 message prevents email enumeration; disabled accounts return 403 `user_disabled`.
- **FR-07:** Single-flight token refresh (`POST /api/v1/auth/refresh`) handled transparently by frontend Axios interceptor.
- **FR-08:** Current profile (`GET /api/v1/auth/me`) and password change (`POST /api/v1/auth/change-password`).
- **FR-09:** Rate limiting on all `/auth/*` endpoints (sliding window per IP: register 5/min, login 10/min, refresh 30/min, change-password 10/min) returning `429` with `Retry-After`.
- **FR-10:** Admin user management (`/users`): list/filter/search users, create agent/admin accounts, update role/active status/name. Enforce `cannot_modify_self` and `last_admin_protection`.

### 4.3 Core Ticket Management
- **FR-11:** Create ticket (`POST /api/v1/tickets`) with title, description, category, optional priority (default `medium`), and optional initial assignment (staff). Auto-generates sequential `ticket_number` (e.g., `TMS-000007`) and calculates `sla_due_at` based on priority.
- **FR-12:** List tickets (`GET /api/v1/tickets`) with URL-synced filters (`status`, `priority`, `category_id`, `assigned_agent_id` incl. `me`/`unassigned`, `reporter_id`, `search`, `is_overdue`), sorting, and pagination (`page`, `page_size` up to 100).
- **FR-13:** Ticket detail view (`GET /api/v1/tickets/{id}`) displaying metadata, SLA overdue indicator, category, reporter, assignee, AI suggestion banner (staff only), status history timeline, and comment thread.
- **FR-14:** Server-enforced workflow state machine (`PATCH /api/v1/tickets/{id}/status`):
  - Allowed transitions governed in `app/services/ticket.py` (`open ↔ in_progress → resolved → closed`; customer reopen `closed → open`).
  - Records `resolved_at`, `closed_at`, and immutable `ticket_status_history` rows.
  - Invalid transitions return `409 invalid_state_transition`.
- **FR-15:** Assignment (`PATCH /api/v1/tickets/{id}/assignment`): Admin assigns/unassigns any agent or admin; Agent self-claims from unassigned queue or unassigns self.
- **FR-16:** Delete ticket (`DELETE /api/v1/tickets/{id}`): Admin only.

### 4.4 Comments & Internal Notes
- **FR-17:** Public comments visible to ticket reporter, agents, and admins (`POST /api/v1/tickets/{tid}/comments`).
- **FR-18:** Internal notes (`is_internal: true`) restricted to agents and admins; filtered out of customer API responses.
- **FR-19:** First non-internal staff comment sets `first_response_at`.
- **FR-20:** Customer comment on a `closed` ticket automatically reopens it (`closed → open`) with history + notifications.
- **FR-21:** Edit comment (author within 15-minute window) and delete comment (author or admin).

### 4.5 Categories
- **FR-22:** Pre-seeded IT helpdesk categories: Hardware, Software, Network, Access/Permissions, Email, Other.
- **FR-23:** Admin can create and update/deactivate categories (`POST /categories`, `PATCH /categories/{id}`).

### 4.6 Notifications & Dashboards
- **FR-24:** In-app notifications generated on ticket assignment, status change, and new comments.
- **FR-25:** Notification bell in `AppShell` polls `GET /notifications/unread-count` every 60 seconds, with mark-read and mark-all-read actions.
- **FR-26:** Role-aware Dashboard (`/dashboard`):
  - **Admin:** Totals, unassigned active count, tickets by status (pie chart), by priority (bar chart), by category (horizontal bar chart), and agent workload list.
  - **Agent:** Assigned active count, unassigned queue count, total resolved by me.
  - **Customer:** Open, in-progress, resolved, and total ticket counts.
  - All roles see a Recent Tickets quick-access list.

### 4.7 AI Assistant (Human-in-the-Loop, Pluggable Provider)
- **FR-27:** **Auto-classification:** Triggered as a non-blocking FastAPI `BackgroundTask` after ticket creation. Populates `ai_category_suggestion` and `ai_priority_suggestion`. Ticket creation must never fail or block if the AI provider errors.
- **FR-28:** **Suggestion UI (Staff only):** Displays suggested category and priority on `TicketDetailPage` with **Apply** (updates ticket via `PATCH`) and **Dismiss** (`clear_ai_suggestions: true`).
- **FR-29:** **Draft Reply (`POST /api/v1/tickets/{id}/ai/draft-reply`):** Accessible to assigned agent or admin (403 otherwise). Inserts suggested reply into the composer for human review/editing — never auto-sends.
- **FR-30:** **Summarization (`POST /api/v1/tickets/{id}/ai/summarize`):** Accessible to assigned agent or admin (403 otherwise). Returns a concise 2–3 sentence thread summary.
- **FR-31:** **Pluggable Providers (`app/services/ai/provider.py`):**
  - `heuristic` (default, deterministic, offline — used in all automated tests and zero-key deployments).
  - `openai` (`OPENAI_API_KEY`, default `gpt-4o-mini`).
  - `nvidia` (`NVIDIA_API_KEY`, NVIDIA NIM OpenAI-compatible endpoint, default `qwen/qwen4-35b-a3b`).
  - **Automatic Fallback:** Any LLM error, timeout, or malformed JSON automatically falls back to `HeuristicProvider`.

---

## 5. Non-Functional Requirements

| Category | Requirement |
|----------|-------------|
| **Security** | Bcrypt password hashing, JWT `type` claim separation, CORS locked to configured production origins, no leaked stack traces (global 500 handler returns unified `{detail, code, errors}` shape), RBAC enforced server-side on every endpoint |
| **Reliability** | Health check endpoint (`GET /health`) verifies DB connectivity; frontend retries transient GET failures (network blips, 502/503/504) twice with exponential backoff; React `ErrorBoundary` catches render crashes |
| **Performance** | Async SQLAlchemy 2.0 + `asyncpg` connection pool; paginated list endpoints; AI classification offloaded to background task |
| **Maintainability** | Strict layering (`routers → services → models`); Alembic database migrations; Ruff lint/format + TypeScript strict build; pytest suite against real PostgreSQL test DB |
| **Responsiveness** | Fully responsive landing page, auth views, dashboard, and ticket workflows from mobile (`375px`) to desktop |
| **Accessibility** | Semantic HTML, visible keyboard focus rings, sufficient contrast on zinc surfaces and semantic status/priority badges, `prefers-reduced-motion` friendly |
| **Testability** | Zero tests depend on live LLM APIs; backend suite runs deterministically on `heuristic` provider (`75+` passing tests) |

---

## 6. Architecture & Deployment Specification

### 6.1 Production Topology
```text
┌─────────────────────────────┐        HTTPS (REST / JSON)        ┌──────────────────────────────┐
│  Netlify / Cloudflare Pages │ ────────────────────────────────▶ │       Render Web Service     │
│  Single React 18 + Vite SPA │   VITE_API_BASE_URL=https://...   │   FastAPI + Uvicorn (async)  │
│  • /         (Landing Page) │   CORS: BACKEND_CORS_ORIGINS      │   • /api/v1/*                │
│  • /login    (Auth)         │                                   │   • /health                  │
│  • /register (Auth)         │                                   │   • /docs (OpenAPI)          │
│  • /dashboard, /tickets ... │                                   └──────────────┬───────────────┘
└─────────────────────────────┘                                                  │
                                                                 asyncpg / TLS   │
                                                                 ┌───────────────▼──────────────┐
                                                                 │      Render PostgreSQL       │
                                                                 │  Tables, Enums & Sequences   │
                                                                 └───────────────┬──────────────┘
                                                                                 │
                                                                 Optional HTTPS  │ (graceful fallback
                                                                 ┌───────────────▼──────────────┐
                                                                 │   NVIDIA NIM / OpenAI API    │
                                                                 │  (or offline Heuristic mode) │
                                                                 └──────────────────────────────┘
```

### 6.2 Render Backend Configuration
- **Root Directory:** `backend`
- **Build Command:** `pip install --upgrade pip && pip install .`
- **Start Command:** `alembic upgrade head && python -m app.db.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/health`
- **Environment Variables:**
  - `APP_ENV=production`
  - `DATABASE_URL` or `DB_CONNECTION_STRING` (auto-normalized to `postgresql+asyncpg://`)
  - `SECRET_KEY` (generated 64-char random secret)
  - `BACKEND_CORS_ORIGINS` (JSON array or comma-separated list, e.g. `https://your-site.netlify.app,https://your-site.pages.dev`)
  - `SEED_ADMIN_PASSWORD` (strong production admin password)
  - `AI_PROVIDER` (`heuristic`, `nvidia`, or `openai`)
  - `NVIDIA_API_KEY` / `OPENAI_API_KEY` (optional; falls back to `heuristic` if omitted or unreachable)

### 6.3 Netlify / Cloudflare Pages Frontend Configuration
- **Base Directory:** `frontend`
- **Build Command:** `npm run build`
- **Publish Directory:** `dist`
- **SPA Routing:** `frontend/public/_redirects` (`/* /index.html 200`) handles direct navigation and refreshes on `/login`, `/register`, `/dashboard`, `/tickets/:id`, etc. on both Netlify and Cloudflare Pages.
- **Environment Variable:**
  - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api/v1`

---

## 7. Design System Alignment (Landing Page ↔ App)

The landing page and the authenticated workspace share **one design token file** (`frontend/src/index.css`) so the transition from `/` to `/login` to `/dashboard` feels like a single product:

- **Palette:** Neutral monochrome zinc tokens (`--background`, `--foreground`, `--card`, `--muted`, `--border`, `--primary`) with semantic pastel badges strictly reserved for ticket statuses (`open` blue, `in_progress` amber, `resolved` emerald, `closed` gray) and priorities (`low` gray, `medium` sky, `high` orange, `urgent` red) — reusing the exact `StatusBadge` and `PriorityBadge` components from the app.
- **Typography:** Clean geometric sans-serif system stack matching Tailwind/shadcn defaults for UI, `font-mono` reserved strictly for ticket IDs (`TMS-000142`), and sentence-case labels throughout.
- **Brand Mark:** `Ticket` icon (`lucide-react`) + **AI TMS** wordmark matching `AppShell.tsx`.
- **Component Language:** `Card`, `Button`, `Badge`, crisp `1px` borders, generous whitespace, and zero off-brand neon/gradient clutter.

---

## 8. Data Model & API Summary

Detailed authoritative schemas and endpoint contracts remain in:
- [docs/02-architecture.md](./docs/02-architecture.md) — System architecture & ticket state machine
- [docs/03-database-schema.md](./docs/03-database-schema.md) — PostgreSQL tables, enums, sequences (`ticket_number_seq`), indexes
- [docs/04-api-specification.md](./docs/04-api-specification.md) — REST contracts, error envelope, pagination, rate limits
- [docs/05-authentication-and-rbac.md](./docs/05-authentication-and-rbac.md) — JWT claims & permission matrix
- [docs/09-ai-agent-plan.md](./docs/09-ai-agent-plan.md) — AI provider abstraction & human-in-the-loop design

---

## 9. Success Metrics & Verification Criteria

| Metric | Target |
|--------|--------|
| Backend automated tests | All pytest tests green against PostgreSQL test DB (`75+` tests) |
| Backend lint | `ruff check app tests` passes cleanly |
| Frontend type-check & build | `npm run build` (`tsc -b && vite build`) passes with zero errors |
| Live deployment health | Render `/health` returns `{"status": "ok", "db": "ok"}` |
| End-to-end live flow | Visit `/` → Register/Login → Create Ticket → AI classification appears → Agent claims, drafts reply, summarizes, resolves → Customer sees update and closes |
| Cross-origin security | Frontend calls Render API over HTTPS using `VITE_API_BASE_URL` with exact CORS origin allowlist |

---

## 10. Release Roadmap

- **v0.1 (Completed):** Scaffolding, Auth/JWT, Core Tickets, Comments, Categories, Role-based Scoping, 63+ pytest tests.
- **v0.2 (Completed):** In-app Notifications, Role-aware Dashboard with Recharts, `/auth/*` rate limiting, error hardening, Demo seeder.
- **v0.3 (Completed):** Pluggable AI Agent (auto-classification, draft replies, summarization) with `heuristic` / `openai` / `nvidia` providers.
- **v1.0 (Current Release):** Unified Landing Page matching AppShell design, detailed `PRD.md`, Render backend blueprint & config hardening, Netlify/Cloudflare Pages SPA deployment config (`_redirects`, `netlify.toml`, `VITE_API_BASE_URL`).
- **v1.1 (Future):** Frontend test suite (Vitest + RTL + MSW), refresh token rotation, audit log viewer, mobile polish pass.
- **v2.0 (Deferred):** Smart routing, duplicate detection, AI suggestion accuracy metrics, WebSocket notifications, email alerts.

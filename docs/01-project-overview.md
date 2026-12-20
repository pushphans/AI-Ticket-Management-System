# 01 — Project Overview

## AI Ticket Management System (TMS)

Ek **IT Helpdesk Ticket Management System** jo portfolio project ke taur par banaya ja raha hai.
Users tickets create kar sakte hain, agents unhe assign/resolve kar sakte hain, aur admins poore
system ko manage kar sakte hain. Future phase mein ek **AI Agent** add kiya jayega jo tickets ko
automatically classify, prioritize aur respond karega.

---

## 1. Goals

| # | Goal | Kaise achieve hoga |
|---|------|--------------------|
| 1 | Production-quality full-stack application | FastAPI + React TS + PostgreSQL, proper structure, testing |
| 2 | Role-based access control | JWT auth with Admin / Agent / Customer roles |
| 3 | Complete ticket lifecycle | Open → In Progress → Resolved → Closed workflow |
| 4 | Clean, modern UI | shadcn/ui + Tailwind CSS, responsive design |
| 5 | AI agent integration (Phase 3) | Auto-classification, suggested responses, ticket summarization |

---

## 2. Tech Stack

### Backend
- **Python 3.12+**
- **FastAPI** — async web framework, auto OpenAPI docs (`/docs`)
- **SQLAlchemy 2.0** (ORM, async) + **Alembic** (migrations)
- **PostgreSQL 16** — local instance
- **Pydantic v2** — request/response validation + settings
- **python-jose / PyJWT** — JWT access + refresh tokens
- **passlib[bcrypt]** — password hashing
- **pytest + httpx** — backend testing

### Frontend
- **React 18 + TypeScript**
- **Vite** — build tool
- **TanStack Query (v5)** — server state / API data fetching
- **shadcn/ui + Tailwind CSS** — UI components & styling
- **React Router v6** — routing
- **Zod + React Hook Form** — form validation
- **Axios** — HTTP client with interceptors (token refresh)

### Infrastructure / Tooling
- **Docker Compose** — sirf PostgreSQL ke liye (dev convenience)
- **ruff + mypy** — linting & type checking (backend)
- **ESLint + Prettier** — frontend

---

## 3. Users & Roles

| Role | Capabilities |
|------|-------------|
| **Customer** | Ticket create karna, apne tickets dekhna, comments add karna, ticket reopen karna (closed hone par bhi), apni profile manage karna |
| **Agent** | Apne assigned tickets work karna, status update karna, priority set karna, comments/replies, tickets ko assign/unassign karna, knowledge base articles (future) |
| **Admin** | Sab kuch (agents ka), plus: user management (create/disable users, role change), sab tickets dekhna/assign karna, categories manage karna, dashboard analytics |

### Ticket Ownership Rules
- Customer **sirf apne tickets** dekh sakta hai.
- Agent **assigned tickets** + unassigned queue dekh sakta hai (queue se claim kar sakta hai).
- Admin **sab tickets** dekh aur manage kar sakta hai.

---

## 4. Core Features (MVP — Phase 1 & 2)

### Authentication
- [x] Register (customer self-signup)
- [x] Login with JWT (access + refresh token)
- [x] Logout / token refresh
- [x] Admin-created accounts for agents/admins

### Tickets
- [x] Create ticket (title, description, category, priority)
- [x] List tickets with filters (status, priority, category, assignee) + search + pagination
- [x] Ticket detail view with full history
- [x] Status transitions (workflow rules enforce honge)
- [x] Assignment (admin/agent assign; agent self-claim from queue)
- [x] Comments / internal notes (internal notes customers ko nahi dikhengi)
- [x] Priority levels: Low / Medium / High / Urgent
- [x] SLA due timestamp (auto-calculate on create based on priority)

### Categories & Tags
- [x] Pre-defined IT helpdesk categories (Hardware, Software, Network, Access/Permissions, Email, Other)
- [x] Admin can add custom categories

### Dashboard & Analytics
- [x] Admin: tickets by status/priority/category charts, agent workload
- [x] Agent: "My Tickets" view with counts
- [x] Customer: "My Tickets" summary

### Notifications (Phase 2)
- [x] In-app notifications (bell icon) — ticket assigned, status changed, new comment
- [ ] Email notifications (stretch goal)

---

## 5. Future Phase — AI Agent (Phase 3, baad mein discuss hoga)

Planned AI capabilities (abhi implement nahi karna, sirf architecture mein jagah rakhna):

1. **Auto-classification** — ticket create hote hi category + priority suggest karna
2. **Smart routing** — right agent/team ko assign karna
3. **Suggested responses** — agent ke liye draft reply generate karna
4. **Ticket summarization** — long threads ka summary
5. **Duplicate detection** — similar existing tickets find karna

Iske liye backend mein ek `services/ai/` module aur `tickets` table mein AI-related fields
(`ai_category_suggestion`, `ai_priority_suggestion`) ka scope rakha jayega.
**Details Phase 3 planning session mein decide hongi** (LLM provider, agent framework, etc.).

---

## 6. Portfolio Value — kya dikhata hai yeh project

- **Async Python** — FastAPI + SQLAlchemy async
- **RBAC design** — role-based permissions properly enforced
- **State machine** — ticket workflow with valid transitions
- **Real-world patterns** — pagination, filtering, audit trail, refresh tokens
- **Modern React** — server-state management (TanStack Query), typed API client
- **Testing** — pytest backend tests, component-level frontend tests
- **Clean commits & docs** — professional repo hygiene

---

## 7. Repository Structure (high level)

```
AI-Ticket-Management-System/
├── docs/                    # Yeh documentation
├── backend/                 # FastAPI application
├── frontend/                # React + Vite application
├── docker-compose.yml       # PostgreSQL (dev)
└── README.md
```

Detailed folder structures ke liye dekho: [02-architecture.md](./02-architecture.md)

---

## 8. Document Index

| Doc | Contents |
|-----|----------|
| [01-project-overview.md](./01-project-overview.md) | Goals, stack, roles, features |
| [02-architecture.md](./02-architecture.md) | System architecture, folder structure, design patterns |
| [03-database-schema.md](./03-database-schema.md) | Tables, relationships, migrations, seed data |
| [04-api-specification.md](./04-api-specification.md) | REST endpoints, request/response contracts |
| [05-authentication-and-rbac.md](./05-authentication-and-rbac.md) | JWT flow, permission matrix |
| [06-frontend-specification.md](./06-frontend-specification.md) | Pages, components, routing, state |
| [07-development-roadmap.md](./07-development-roadmap.md) | Phased implementation plan |
| [08-setup-and-conventions.md](./08-setup-and-conventions.md) | Local setup, env vars, git conventions |
| [09-ai-agent-plan.md](./09-ai-agent-plan.md) | AI agent design: classification, draft replies, summarization |
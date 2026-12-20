# AI Ticket Management System

A full-stack **IT Helpdesk Ticket Management System** — FastAPI + React TypeScript + PostgreSQL,
with a future-phase AI agent for auto-classification and smart responses.

> **Status:** Planning & documentation complete. Implementation starts from Phase 0
> (see [Development Roadmap](./docs/07-development-roadmap.md)).

## Tech Stack

- **Backend:** Python 3.12, FastAPI (async), SQLAlchemy 2.0, Alembic, PostgreSQL 16, JWT auth
- **Frontend:** React 18 + TypeScript, Vite, TanStack Query, shadcn/ui + Tailwind CSS
- **AI Agent:** Phase 3 (planned — auto-classification, smart routing, suggested responses)

## Documentation

Implementation ke liye saari details `docs/` mein hain:

| Doc | Contents |
|-----|----------|
| [01 — Project Overview](./docs/01-project-overview.md) | Goals, tech stack, roles, feature list |
| [02 — Architecture](./docs/02-architecture.md) | System design, folder structure, ticket workflow state machine |
| [03 — Database Schema](./docs/03-database-schema.md) | Tables, enums, indexes, migrations, seed data |
| [04 — API Specification](./docs/04-api-specification.md) | REST endpoints, request/response contracts, status codes |
| [05 — Authentication & RBAC](./docs/05-authentication-and-rbac.md) | JWT flow, permission matrix, security checklist |
| [06 — Frontend Specification](./docs/06-frontend-specification.md) | Pages, components, routing, state management |
| [07 — Development Roadmap](./docs/07-development-roadmap.md) | Phased plan: Phase 0 → Phase 4 (AI last) |
| [08 — Setup & Conventions](./docs/08-setup-and-conventions.md) | Local setup, env vars, commands, testing conventions |

## Quick Start (after implementation)

```bash
docker compose up -d postgres     # PostgreSQL 16
cd backend && pip install -e ".[dev]" && alembic upgrade head && uvicorn app.main:app --reload
cd frontend && npm install && npm run dev
```

## License

MIT (personal portfolio project)
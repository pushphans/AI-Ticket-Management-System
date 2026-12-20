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

Interactive API docs (auto-generated) are available at `http://localhost:8000/docs` when the
backend is running (Swagger UI + ReDoc).

Key design documents (architecture, database schema, API spec, RBAC matrix, AI agent plan)
are maintained privately and not included in this repository.

## Quick Start (after implementation)

```bash
docker compose up -d postgres     # PostgreSQL 16
cd backend && pip install -e ".[dev]" && alembic upgrade head && uvicorn app.main:app --reload
cd frontend && npm install && npm run dev
```

## License

MIT (personal portfolio project)
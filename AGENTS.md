# AGENTS.md

## Repo state

**Docs-only, pre-implementation.** No code exists yet — no `backend/`, no `frontend/`, no manifests, no CI. The `docs/` folder is the specification that implementation must follow. If asked to "build" or "implement", follow the roadmap, don't invent architecture.

## Source of truth

`docs/` (8 numbered files) defines everything: stack, schema, API contracts, RBAC, frontend spec, phased roadmap, setup. **Read the relevant doc before changing anything**; when implementation begins, update `docs/03` (schema) and `docs/04` (API) in the same change if contracts shift. `README.md` is just an index.

## Locked decisions (do not re-litigate without the user)

- Stack: FastAPI (async, SQLAlchemy 2.0, Alembic) + React 18/TS (Vite, TanStack Query v5, shadcn/ui + Tailwind) + PostgreSQL 16.
- Auth: JWT (access + refresh), roles `admin`/`agent`/`customer`. Customers self-register only; agents/admins are created by admins.
- Ticket workflow state machine and valid transitions are defined in `docs/02-architecture.md` §5 — enforce server-side.
- **AI agent is Phase 3 and explicitly deferred.** Do not implement or design AI features now; only the reserved hooks exist (`tickets.ai_*_suggestion` columns, `app/services/ai/`). The user will hold a separate planning session first.

## Workflow conventions (from docs/07 and docs/08)

- Work phase by phase (Phase 0 scaffolding → 1 MVP → 2 polish → 3 AI → 4 stretch); each phase has a "Done jab" checklist. Don't skip ahead.
- Conventional commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`); small focused commits; phase tags `v0.1-phase-1`, etc.
- Docs are written in Hinglish (Hindi-English mix) — match that tone in docs; code/comments in English.

## Once code exists

Planned layout (not created yet): `backend/` (layered: `app/api/v1` routers → `app/services` business logic → `app/crud`/`app/models`; no HTTP logic in services, no business logic in routers), `frontend/` (TanStack Query for server state, React Context for auth), `docker-compose.yml` for Postgres only. Dev DB: `tms`/`tms`/`tms` on port 5432. Backend tests: pytest against a separate `tms_test` database.
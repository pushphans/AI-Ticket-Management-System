# AGENTS.md

## Repo state

**Implementation in progress (Phase 2 partial).** Backend + frontend MVP live:
- `backend/` — FastAPI async app, **63 pytest tests green** (real PostgreSQL test DB)
- `frontend/` — React 18 + TS + Vite, builds clean
- Local PostgreSQL 18 (Windows service, no Docker): DBs `ai_tms` + `ai_tms_test`,
  credentials in repo-root `.env` (`DB_CONNECTION_STRING`, `TEST_DB_CONNECTION_STRING`)

## Source of truth

`docs/` (8 numbered files) defines stack, schema, API contracts, RBAC, frontend spec,
roadmap. **Read the relevant doc before changing anything**; update `docs/03` (schema) and
`docs/04` (API) in the same change when contracts shift. `docs/07` has a live progress block.

## Locked decisions (do not re-litigate without the user)

- Stack: FastAPI (async, SQLAlchemy 2.0, Alembic) + React 18/TS (Vite, TanStack Query v5, shadcn/ui + Tailwind v4) + PostgreSQL 16+.
- Auth: JWT (access + refresh, `type` claim separates them), roles `admin`/`agent`/`customer`. Customers self-register only.
- Ticket workflow state machine: `docs/02-architecture.md` §5 — enforced server-side in `app/services/ticket.py`.
- **AI agent is Phase 3 and explicitly deferred.** Do not implement AI features without the user's planning session. Reserved hooks: `tickets.ai_*_suggestion` columns, `app/services/ai/`.

## Dev commands (verified)

```powershell
# backend (from backend/, venv at backend/.venv)
.\.venv\Scripts\python.exe -m pytest -q          # full suite (~80s, needs both DBs)
.\.venv\Scripts\ruff.exe check app tests --fix   # lint
.\.venv\Scripts\ruff.exe format app tests        # format
.\.venv\Scripts\alembic.exe upgrade head         # migrations
.\.venv\Scripts\python.exe -m app.db.seed        # admin + categories
.\.venv\Scripts\python.exe -m app.db.seed_demo   # 20 demo tickets/users (password Demo1234!)
.\.venv\Scripts\uvicorn.exe app.main:app --port 8000 --reload

# frontend (from frontend/)
npm run dev        # :5173, proxies /api -> :8000
npm run build      # tsc -b && vite build (must stay clean)
```

Backend test suite needs `ai_tms_test` database; conftest recreates schema per session and
truncates between tests. Rate limiter resets automatically between tests (conftest fixture).

## Gotchas (hard-won)

- **pytest-asyncio 1.5**: `asyncio_default_fixture_loop_scope` AND `asyncio_default_test_loop_scope` must both be `"session"` (pyproject.toml) or async fixtures/tests fight over event loops.
- **PowerShell string replaces**: backtick-n (`` `n ``) inside single quotes does NOT expand — never use `-replace` with `` `n `` for multi-line edits; use the edit tool instead (this bit us twice).
- **shadcn CLI bug**: `npx shadcn@latest add X` creates a literal `@` directory (`@\components\ui\...`) instead of using the alias — move files to `src/components/ui/` and delete `@` after adding.
- **TypeScript (Vite template)**: `baseUrl` is removed in this TS version — `paths` alone works.
- **email-validator** rejects `.local` TLDs — demo accounts use `@tms.dev`.
- Standalone SQL sequences are NOT emitted by Alembic autogenerate — `ticket_number_seq` is created manually in the initial migration.
- PG enums use lowercase values via `values_callable=_enum_values` (docs/03); don't remove it.
- Async SQLAlchemy: relationships used in serialization must be `lazy="selectin"`/`"joined"` (MissingGreenlet otherwise).

## Workflow conventions

- **TDD is the expected mode**: write failing tests first, then implement, then run full suite.
- Phase-by-phase per `docs/07`; conventional commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`).
- Docs are Hinglish; code/comments/commit messages in English.
- Demo credentials: `admin@tms.dev` / `Admin123!`; demo users `*.dev` / `Demo1234!`.

## Architecture notes (non-obvious)

- Layering: routers (`app/api/v1/`) → services (`app/services/`) → models. Services raise
  `DomainError` subclasses (`app/core/exceptions.py`); `main.py` maps them to HTTP. Routers
  never contain business logic.
- Rate limiting: custom in-memory sliding window (`app/core/rate_limit.py`), per-IP per-path,
  applied to `/auth/*` only. Single-process assumption — revisit if we scale workers.
- Error contract: all errors return `{detail, code, errors}`. Frontend `apiError()` in
  `src/api/client.ts` renders them; GET requests retry twice on network blips/502/503/504
  with backoff; 401 triggers single-flight token refresh; React `ErrorBoundary` catches
  render crashes.
- Frontend filters live in the URL (`useSearchParams`); TanStack Query keys in
  `src/hooks/useTickets.ts` (`ticketKeys`).
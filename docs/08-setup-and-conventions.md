# 08 — Setup & Conventions

## 1. Prerequisites

| Tool | Version | Check |
|------|---------|-------|
| Python | 3.12+ | `python --version` |
| Node.js | 20+ (LTS) | `node --version` |
| Docker Desktop | latest | `docker --version` |
| Git | any recent | `git --version` |
| PostgreSQL | 16 (via Docker — local install optional) | `docker ps` |

---

## 2. First-Time Setup

> **Reality note (Dec 2026):** dev machine par Docker nahi hai — PostgreSQL 18 Windows service
> ke roop mein locally installed hai. Neeche Docker option reference hai; actual setup mein
> `.env` (repo root) mein `DB_CONNECTION_STRING` aur `TEST_DB_CONNECTION_STRING` point karte
> hain local server par (`ai_tms` + `ai_tms_test` databases).

### 2.1 Database

**Option A — local PostgreSQL (current setup):** `ai_tms` aur `ai_tms_test` databases banao:

```sql
CREATE DATABASE ai_tms;
CREATE DATABASE ai_tms_test;
```

**Option B — Docker (reference):**

```bash
# repo root se
docker compose up -d postgres
```

`docker-compose.yml` (reference):

```yaml
services:
  postgres:
    image: postgres:16-alpine
    container_name: tms-postgres
    environment:
      POSTGRES_USER: tms
      POSTGRES_PASSWORD: tms
      POSTGRES_DB: tms
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U tms"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
```

### 2.2 Backend

```bash
cd backend

# virtual env (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"        # ya: pip install -r requirements.txt + dev extras

copy .env.example .env         # phir .env edit karo (SECRET_KEY generate karo)
# PowerShell: SECRET_KEY generate:
# -join ((48..57)+(97..122) | Get-Random -Count 64 | % {[char]$_})

# migrations + seed
alembic upgrade head
python -m app.db.seed

# run
uvicorn app.main:app --reload --port 8000
# → http://localhost:8000/docs
```

### 2.3 Frontend

```bash
cd frontend
npm install
copy .env.example .env         # VITE_API_BASE_URL=/api/v1 (proxy mode)
npm run dev
# → http://localhost:5173
```

Vite proxy (`vite.config.ts`):

```ts
server: {
  proxy: {
    "/api": { target: "http://localhost:8000", changeOrigin: true },
  },
},
```

---

## 3. Environment Variables

### `backend/.env`

```bash
# App
APP_ENV=dev                    # dev | prod
BACKEND_CORS_ORIGINS=["http://localhost:5173"]

# Database
DATABASE_URL=postgresql+asyncpg://tms:tms@localhost:5432/tms

# Auth
SECRET_KEY=change-me-64-chars-random
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Seed (dev only)
SEED_ADMIN_PASSWORD=Admin123!
```

### `frontend/.env`

```bash
VITE_API_BASE_URL=/api/v1
```

Rules: `.env` gitignored; `.env.example` committed aur updated rakho jab bhi naya var add ho.

---

## 4. Daily Development Commands

### Backend

```bash
# from backend/, venv activated
uvicorn app.main:app --reload          # dev server
ruff check . && ruff format .          # lint + format
mypy app                               # type check
pytest                                 # tests
pytest -k workflow -v                  # specific tests
alembic revision --autogenerate -m "add X table"   # migration
alembic upgrade head                   # apply
alembic downgrade -1                   # rollback one
```

### Frontend

```bash
npm run dev            # dev server
npm run build          # production build (tsc + vite)
npm run lint           # eslint
npx shadcn@latest add <component>    # add UI component
```

---

## 5. Code Conventions

### Python (backend)
- Python 3.12 syntax; **type hints har function par** (mypy strict-ish).
- `ruff` for lint+format (line length 100).
- Async everywhere DB touch ho (`async def`, `await session.execute(...)`).
- Naming: `snake_case` functions/vars, `PascalCase` classes, modules chhote aur focused.
- Pydantic schemas: `*Create` (request), `*Update` (partial), `*Read` (response).
- Docstrings: non-obvious logic par only (short, English).

### TypeScript (frontend)
- `strict: true` tsconfig.
- Functional components + hooks only; `interface` for object shapes.
- File naming: components `PascalCase.tsx`, hooks/utils `camelCase.ts`.
- No `any` — `unknown` + narrowing, ya proper types.
- shadcn/ui components `components/ui/` mein generated hain — edit sparingly.

### Git
- Branch per feature: `feat/auth-endpoints`, `fix/ticket-filters`, `chore/setup`.
- Conventional commits: `feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:`.
- Small, focused commits; Phase tags (`v0.1-phase-1`).

---

## 6. Testing Conventions

### Backend (`backend/tests/`)
- `conftest.py`: test DB (`tms_test` — separate database), fixtures: `db_session`,
  `client` (httpx AsyncClient with ASGITransport), `auth_headers` factory
  (customer/agent/admin tokens).
- Test naming: `test_<feature>_<scenario>_<expectation>` e.g.
  `test_status_transition_from_closed_to_in_progress_is_rejected`.
- Har endpoint ke liye minimum: happy path + auth failure + RBAC failure + validation failure.
- Workflow rules ke liye exhaustive transition matrix test.

### Frontend (`frontend/src/**/*.test.tsx`)
- Vitest + RTL + MSW.
- Focus: form validation, badge mappings, route guards — not implementation details.

---

## 7. Troubleshooting

| Problem | Fix |
|---------|-----|
| `asyncpg` install fail on Windows | `pip install asyncpg` (wheels available 3.12 ke liye); purana Python use mat karo |
| Port 5432 busy | Local PG service stop karo ya compose port change karo (`5433:5432` + `.env` update) |
| CORS errors in browser | `BACKEND_CORS_ORIGINS` mein exact origin check karo (trailing slash nahi) |
| Alembic `target database` error | `DATABASE_URL` asyncpg driver wala hona chahiye (`postgresql+asyncpg://`) |
| Vite proxy 404 | Backend `--port 8000` par chal raha hai? `/api/v1` prefix proxy target se match karo |
| bcrypt passlib warning | `bcrypt<4.1` pin karo ya `passlib`替代 me `bcrypt` direct use (Phase 1 decision) |

---

## 8. Definition of Done (per task)

1. Code likha + typed/linted
2. Tests added/updated (backend) ya manually verified (frontend, Phase 1 mein)
3. Docs updated agar API/schema change hua (04/03 docs)
4. Meaningful commit
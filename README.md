# AI Ticket Management System (AI TMS)

A full-stack **IT Helpdesk Ticket Management System** built with **FastAPI**, **React + TypeScript**, and **PostgreSQL**, featuring role-based workflows, SLA tracking, in-app notifications, analytics dashboards, a unified landing page, and a pluggable human-in-the-loop **AI Assistant** (auto-classification, draft replies, and summarization).

> **Product Requirements:** See [PRD.md](./PRD.md) for the complete product specification, architecture, RBAC matrix, and deployment plan.

## Tech Stack

- **Backend:** Python 3.12, FastAPI (async), SQLAlchemy 2.0, Alembic, PostgreSQL 16+, JWT auth
- **Frontend:** React + TypeScript, Vite, TanStack Query v5, shadcn/ui, Tailwind CSS v4, Recharts
- **AI Assistant:** Pluggable provider (`heuristic` offline default, `nvidia` NIM, or `openai`) with automatic heuristic fallback

## Local Development

### Backend
```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m app.db.seed
.\.venv\Scripts\python.exe -m app.db.seed_demo   # optional: 20 demo tickets/users
.\.venv\Scripts\uvicorn.exe app.main:app --port 8000 --reload
```

Interactive API docs: `http://localhost:8000/docs`  
Health check: `http://localhost:8000/health`

### Frontend (App + Landing Page)
```powershell
cd frontend
npm install
npm run dev      # http://localhost:5173 (proxies /api -> http://localhost:8000)
```

- `/` — Public landing page (shares the exact design system and interactive ticket preview with the app)
- `/login` / `/register` — Authentication
- `/dashboard` / `/tickets` / `/users` — Role-based workspaces

### Tests & Build Verification
```powershell
# Backend (requires ai_tms_test PostgreSQL DB)
cd backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check app tests

# Frontend
cd frontend
npm run build
```

## Cloud Deployment

### 1. Backend + PostgreSQL on Render
A ready-to-use Blueprint is included at [render.yaml](./render.yaml).
- **Root Directory:** `backend`
- **Build Command:** `pip install --upgrade pip && pip install .`
- **Start Command:** `alembic upgrade head && python -m app.db.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/health`
- **Required Env Vars:**
  - `DATABASE_URL` (auto-provided by Render PostgreSQL, automatically normalized to `postgresql+asyncpg://`)
  - `SECRET_KEY` (generate a strong random string)
  - `BACKEND_CORS_ORIGINS` (e.g. `https://your-site.netlify.app,https://your-site.pages.dev`)
  - `SEED_ADMIN_PASSWORD` (strong password for initial `admin@tms.dev` account)
  - `AI_PROVIDER` (`heuristic`, `nvidia`, or `openai`) plus optional `NVIDIA_API_KEY` / `OPENAI_API_KEY`

### 2. Frontend + Landing Page on Netlify or Cloudflare Pages
Both the landing page (`/`) and the application (`/login`, `/register`, `/dashboard`, `/tickets`) deploy together from `frontend/`.
- **Base Directory:** `frontend`
- **Build Command:** `npm run build`
- **Publish Directory:** `dist`
- **SPA Redirects:** Included via `frontend/public/_redirects` (Netlify & Cloudflare Pages) and `frontend/netlify.toml` (Netlify).
- **Required Env Var:**
  - `VITE_API_BASE_URL=https://<your-render-backend>.onrender.com/api/v1`

## License

MIT

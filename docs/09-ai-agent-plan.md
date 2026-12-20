# 09 — AI Agent Plan (Phase 3)

Scope (user-selected): **1) Auto-classification, 3) Suggested responses, 5) Summarization.**
Smart routing (#2), duplicate detection (#4) — deferred.

---

## 1. Design Principles

1. **Human-in-the-loop:** AI sirf *suggest* karta hai. Customer ko kabhi AI output directly
   apply nahi hota; staff (agent/admin) accept/reject karta hai.
2. **Pluggable provider:** `AIProvider` protocol do implementations:
   - `heuristic` (default) — keyword/template based, **no API key, fully offline**.
     Dev, tests aur demo isi par chalte hain. Deterministic hai isliye tests reliable.
   - `openai` — `OPENAI_API_KEY` set hone par activate. Koi bhi error (network, quota,
     parse failure) par **graceful fallback to heuristic** — feature kabhi hard-fail nahi hota.
3. **Non-blocking:** classification ticket create ke baad **background task** mein hoti hai;
   ticket creation kabhi AI ki wajah se slow nahi hoti.
4. **Stateless on-demand features:** summarize/draft-reply response mein return hote hain,
   DB mein persist nahi hote (suggestions exception: ticket columns par store hoti hain).

---

## 2. Features

### 2.1 Auto-classification (on ticket create)

- Flow: `POST /tickets` → response turant → **BackgroundTask** → classifier →
  `tickets.ai_category_suggestion` + `tickets.ai_priority_suggestion` update.
- UI (TicketDetailPage, staff only): suggestion chip —
  *"AI suggests: Hardware · High — Apply / Dismiss"*.
  Apply = existing `PATCH /tickets/{id}` (priority/category) call.
- Dismiss: suggestion fields null karne ke liye `PATCH` par `clear_ai_suggestions=true` flag.

### 2.2 Suggested responses (draft reply)

- `POST /tickets/{id}/ai/draft-reply` → `{ "draft": "..." }`
- Access: **assigned agent or admin** (403 otherwise).
- UI: comment composer ke paas "Draft with AI" button → draft textarea mein insert
  (agent edit karke bhejta hai; auto-send nahi hota).

### 2.3 Summarization

- `POST /tickets/{id}/ai/summarize` → `{ "summary": "..." }`
- Access: assigned agent or admin.
- Input: ticket title/description/status + public comments (internal notes context mein
  ja sakti hain staff ke liye, par summary output mein internal details highlight nahi honge).
- UI: ticket detail sidebar mein "Summarize" button → summary card.

---

## 3. API Additions

| Method | Path | Auth | Response |
|--------|------|------|----------|
| POST | `/tickets/{id}/ai/summarize` | assigned agent / admin | `{summary}` |
| POST | `/tickets/{id}/ai/draft-reply` | assigned agent / admin | `{draft}` |

`TicketRead` mein do naye fields: `ai_category_suggestion: string | null`,
`ai_priority_suggestion: string | null`.

`PATCH /tickets/{id}` mein: `clear_ai_suggestions: bool = false`.

---

## 4. Backend Structure

```
app/services/ai/
├── __init__.py        # get_ai_provider() factory (env-driven)
├── provider.py        # AIProvider protocol + HeuristicProvider + OpenAIProvider
├── classifier.py      # classify(title, description, categories) -> AISuggestion
├── responder.py       # draft_reply(ticket, comments) -> str
└── summarizer.py      # summarize(ticket, comments) -> str
app/api/v1/ai.py       # /tickets/{id}/ai/* routes
```

Config (`app/core/config.py`): `ai_provider: str = "heuristic"` (`openai` / `nvidia` bhi),
`openai_api_key`, `openai_model`, `nvidia_api_key` (env `NVIDIA_API_KEY`),
`nvidia_model: str = "qwen/qwen4-35b-a3b"`.

**Current setup (Dec 2026):** `AI_PROVIDER=nvidia` — NVIDIA NIM
(`https://integrate.api.nvidia.com/v1`) with model `qwen/qwen4-35b-a3b`.
`OpenAICompatibleProvider` base class hai; `OpenAIProvider` aur `NVIDIAProvider` sirf
base_url/model defaults change karte hain. Koi bhi OpenAI-compatible endpoint
(Ollama, etc.) same pattern se add ho sakta hai.

Heuristic rules (deterministic, testable):
- Category: keyword map (printer/laptop/screen/battery → hardware; vpn/wifi/internet →
  network; password/access/permission → access-permissions; outlook/email/mailbox → email;
  excel/crash/install/teams/jira → software; fallback → other).
- Priority: urgent/blocked/production/down/cannot work → urgent; error/crash/fail/cannot →
  high; request/question/minor → low; else medium.
- Draft reply: category-specific template + ticket context.
- Summary: status + counts + first public comment + latest update (template-based).

---

## 5. Testing Strategy (TDD)

- Unit: heuristic classifier (category + priority cases), summarizer/drafter smoke tests.
- API: create ticket → suggestions appear (background task completes before response in
  tests); summarize/draft access control (customer 403, unassigned agent 403,
  assigned agent/admin 200); clear_ai_suggestions works.
- OpenAI provider: **not** tested against live API (no key in CI) — sirf fallback path
  test hota hai (provider raise kare → heuristic answer).

---

## 6. Frontend

- `types/api.ts`: AI fields + `AISuggestion` types.
- TicketDetailPage:
  - Suggestion chip (staff) with Apply (PATCH) + Dismiss.
  - "Summarize" button → summary card (TanStack Query mutation, cached per ticket).
  - Comment composer: "Draft with AI" button (assigned agent/admin) → inserts into textarea.

---

## 7. Future (out of scope now)

Smart routing (#2), duplicate detection (#4), suggestion accuracy tracking
(accept vs override metrics), streaming responses, per-ticket AI history.
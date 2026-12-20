# 05 — Authentication & RBAC

## 1. Auth Flow

### Registration (Customer only)

```
POST /auth/register {email, full_name, password}
  → validate email unique (409 Conflict)
  → hash password (bcrypt, passlib)
  → create user (role=customer, is_active=true)
  → return tokens + user  (auto-login)
```

### Login

```
POST /auth/login {email, password}
  → fetch user by email
  → verify password (constant-time via passlib)
  → check is_active (403 user_disabled)
  → issue access + refresh JWT
```

Failures par same error message: `"Invalid email or password"` (user enumeration se bachaav).

### Token Structure

```json
// Access token claims
{ "sub": "<user-uuid>", "role": "agent", "type": "access", "exp": 1735000000 }

// Refresh token claims
{ "sub": "<user-uuid>", "type": "refresh", "exp": 1735600000 }
```

- `SECRET_KEY` env se (prod mein strong random: `openssl rand -hex 32`).
- Access: **30 min**, Refresh: **7 days**.
- `type` claim check karna zaroori — refresh token se API call allow nahi honi chahiye.

### Frontend Token Handling (Axios interceptor)

1. Request interceptor: `Authorization: Bearer <access_token>` attach karo.
2. Response interceptor: `401` par → `/auth/refresh` call (single-flight: ek se zyada refresh
   request queue karo, baaki wait karein) → success par original request retry.
3. Refresh bhi fail → `AuthContext.logout()` → `/login` redirect.
4. Access token memory mein rakho (localStorage Phase 2 decision — tradeoff document karo;
   portfolio ke liye localStorage + note acceptable hai, XSS mitigation notes README mein).

### Logout
JWT stateless hai — client tokens discard karta hai. (Phase 2 stretch: refresh token
blacklist table `revoked_tokens`.)

---

## 2. RBAC Design

### Roles Enum
`admin` > `agent` > `customer` (hierarchy nahi — sirf distinct roles with permission sets).

### Permission Matrix

| Action | Customer | Agent | Admin |
|--------|:--------:|:-----:|:-----:|
| Register / Login | ✅ | ✅ | ✅ |
| View own tickets | ✅ | ✅ | ✅ |
| View all tickets | ❌ | ✅ (read) | ✅ |
| Create ticket | ✅ | ✅ | ✅ |
| Edit own ticket (title/desc) | ✅ (open par only) | ❌ | ✅ |
| Change status | Close/reopen own | Assigned par | Har ticket |
| Assign tickets | ❌ | Self-claim only | ✅ (kisi ko bhi) |
| Comment on own/assigned tickets | ✅ | ✅ | ✅ |
| Internal notes | ❌ | ✅ | ✅ |
| Manage users | ❌ | ❌ | ✅ |
| Manage categories | ❌ | ❌ | ✅ |
| View admin dashboard | ❌ | ❌ | ✅ |
| Delete ticket | ❌ | ❌ | ✅ |

### Backend Enforcement

**Dependency pattern (`app/core/deps.py`):**

```python
async def get_current_user(token = Depends(oauth2_scheme), db = Depends(get_db)) -> User: ...

def require_roles(*roles: UserRole):
    async def checker(user: User = Depends(get_current_user)):
        if user.role not in roles:
            raise NotAllowed(f"Requires role: {', '.join(roles)}")
        return user
    return checker

# Router usage:
@router.patch("/{ticket_id}/assignment")
async def assign(..., user: User = Depends(require_roles(UserRole.ADMIN, UserRole.AGENT))): ...
```

**Scoping check (service layer mein, ticket access par):**

```python
def assert_can_view_ticket(user: User, ticket: Ticket):
    if user.role == UserRole.ADMIN: return
    if user.role == UserRole.AGENT: return          # agents read-all
    if ticket.reporter_id == user.id: return        # customers sirf apna
    raise NotFound("Ticket not found")              # 404, not 403 (enumeration safety)

def assert_can_mutate_ticket(user: User, ticket: Ticket):
    if user.role == UserRole.ADMIN: return
    if user.role == UserRole.AGENT:
        if ticket.assigned_agent_id in (None, user.id): return  # unassigned ya self
        raise NotAllowed("Not assigned to you")
    raise NotAllowed("Customers cannot mutate tickets directly")
```

### Frontend Enforcement
- `ProtectedRoute` component: auth check + optional `roles={[...]}` prop.
- Role-based UI: nav items, action buttons (assign, internal note) hide/disable.
- **Note:** frontend hiding UX hai; real enforcement backend par hai.

---

## 3. Password Policy

- Minimum 8 characters, at least 1 letter + 1 number (Zod + backend dono par).
- Bcrypt rounds: default 12.
- Change password: old password verify zaroori.

---

## 4. Security Checklist

- [x] `SECRET_KEY` env-only (`.env` gitignored, `.env.example` committed)
- [x] CORS: specific origins only (dev: `http://localhost:5173`)
- [x] Pydantic validation sab inputs par (max lengths: title 200, comment body 5000, etc.)
- [x] Rate limiting (implemented): custom sliding-window limiter — `/auth/*` par
      brute-force protection (register 5/min, login 10/min, refresh 30/min). 429 + Retry-After.
- [x] Global catch-all exception handler: unhandled errors → generic 500 (internals log
      hote hain, client ko leak nahi hote); frontend ErrorBoundary render crashes catch karta hai
- [x] Hashed passwords only; no password ever in response/log
- [x] SQL injection: SQLAlchemy parameterized queries only
- [x] IDs UUID (enumeration mushkil)
# 06 — Frontend Specification (React + TypeScript)

## 1. Setup

- `npm create vite@latest frontend -- --template react-ts`
- Add: Tailwind CSS, shadcn/ui (`npx shadcn@latest init`), React Router v6, TanStack Query v5,
  Axios, React Hook Form + Zod, Recharts (Phase 2), lucide-react (icons), date-fns.
- `vite.config.ts`: proxy `/api` → `http://localhost:8000` (dev mein CORS avoid ho jata hai).
- Path alias: `@/` → `src/` (vite + tsconfig dono mein).

---

## 2. Routing Map

```
/login                     → LoginPage            (public)
/register                  → RegisterPage         (public)
/                          → Navigate based on role → /dashboard
/dashboard                 → DashboardPage        (any auth)
/tickets                   → TicketListPage       (any auth; role-aware defaults)
/tickets/new               → NewTicketPage        (any auth)
/tickets/:id               → TicketDetailPage     (any auth, scoped)
/users                     → UsersPage            (admin)
/categories                → CategoriesPage       (admin)
/settings/profile          → ProfilePage          (any auth)
/settings/password         → ChangePasswordPage   (any auth)
*                          → NotFoundPage
```

**Guards:**
- `<ProtectedRoute>` — wrapped in `<RequireAuth>`; unauthenticated → `/login?next=<path>`.
- `<RequireRole roles={["admin"]}>` — role na ho → `/dashboard` redirect + toast.

**App shell (authenticated):** left Sidebar (nav role-aware) + Topbar (search, notifications
bell, user menu) + main content area. Mobile: sidebar collapsible (sheet).

---

## 3. Pages & Key Components

### 3.1 Auth Pages
- **LoginPage**: email + password, Zod validation, error toast on 401, redirect to `next` param.
- **RegisterPage**: full_name, email, password + confirm. Submit → auto-login → `/dashboard`.

### 3.2 DashboardPage (role-aware)
- **Customer**: "My Tickets" stat cards (Open / In Progress / Resolved), recent tickets list,
  "New Ticket" CTA.
- **Agent**: My open/in-progress counts, overdue alerts, queue link, recent activity.
- **Admin**: totals by status (bar), by priority (pie), category breakdown, agent workload
  table, overdue count. (Phase 2 — Recharts.)

### 3.3 TicketListPage
- **Filters bar**: status multi-select, priority, category, assignee (`me` / `unassigned` /
  agent name), search input (debounced 300ms), overdue toggle.
- Filters ↔ URL sync (`useSearchParams`).
- **Table** (desktop): ticket_number, title, status badge, priority badge, category, assignee,
  created_at, SLA (colored: green <50%, amber <90%, red overdue).
- Row click → detail. Pagination controls.
- Quick filters tabs (role-aware): "All", "My Tickets" (customer), "Assigned to Me" /
  "Unassigned Queue" (agent), "All Tickets" (admin).
- **Mobile**: card list instead of table.

### 3.4 NewTicketPage
- Form: title, description (textarea), category select, priority select (customer ke liye
  optional — "Help me choose" helper text; Phase 3 mein AI suggestion yahi aayega).
- Zod validation, success → navigate to new ticket detail + toast.

### 3.5 TicketDetailPage
Layout: header (ticket_number, title, status + priority badges, SLA countdown) + 2 columns:
- **Left (main)**: description, **CommentThread**:
  - comments timeline (avatar, name, role chip, time, body)
  - internal notes visually distinct (amber background, "Internal" chip) — customers ko filter
  - composer: textarea + "Add internal note" toggle (agent/admin only)
  - closed ticket par customer composer ki jagah "Reopen Ticket" button
- **Right (sidebar)**: properties card (status dropdown w/ valid transitions only, priority,
  category, assignee dropdown w/ agents list — admin/agent), reporter info, timestamps,
  status history timeline.

**Actions (role-based):**
- Status change: dropdown mein sirf **valid next statuses** dikhao (backend enum map use karo).
- Assign: agent dropdown (admin: kisi ko bhi; agent: "Assign to me" button).
- Optimistic updates TanStack Query se (`onMutate` → `setQueryData`, rollback on error).

### 3.6 UsersPage (Admin)
- Table: name, email, role badge, status (active toggle), created_at, ticket counts.
- Create user dialog (role select: agent/admin), edit dialog, disable confirm dialog.

### 3.7 CategoriesPage (Admin)
- List + create/edit dialog + deactivate toggle (usage count dikhao).

### 3.8 Settings
- ProfilePage: name/email view, avatar color picker (optional flair).
- ChangePasswordPage: current + new + confirm.

---

## 4. Shared Components & Conventions

### Status/Priority Display (`lib/constants.ts`)

```ts
export const STATUS_META: Record<TicketStatus, { label: string; color: string }> = {
  open:        { label: "Open",        color: "bg-blue-100 text-blue-800" },
  in_progress: { label: "In Progress", color: "bg-amber-100 text-amber-800" },
  resolved:    { label: "Resolved",    color: "bg-emerald-100 text-emerald-800" },
  closed:      { label: "Closed",      color: "bg-gray-100 text-gray-600" },
};
export const PRIORITY_META: Record<TicketPriority, { label: string; color: string }> = { ... };
```

Component: `<StatusBadge status={...} />`, `<PriorityBadge priority={...} />`.

### TanStack Query Hooks (`hooks/useTickets.ts`)

```ts
export const ticketKeys = {
  all: ["tickets"] as const,
  list: (filters: TicketFilters) => ["tickets", "list", filters] as const,
  detail: (id: string) => ["tickets", "detail", id] as const,
};

export function useTickets(filters: TicketFilters) {
  return useQuery({ queryKey: ticketKeys.list(filters), queryFn: () => ticketsApi.list(filters) });
}
export function useTicket(id: string) { ... }
export function useUpdateTicketStatus() {
  return useMutation({
    mutationFn: ticketsApi.updateStatus,
    onSuccess: (ticket) => {
      queryClient.invalidateQueries({ queryKey: ticketKeys.detail(ticket.id) });
      queryClient.invalidateQueries({ queryKey: ticketKeys.all });
    },
  });
}
```

Patterns:
- Har list query ka key filters ke saath → cache granularity sahi rahe.
- Mutations ke baad relevant keys invalidate karo (ya targeted `setQueryData`).
- `staleTime: 30_000` global default; notifications `refetchInterval: 60_000` (Phase 1 polling).

### API Client (`api/client.ts`)

```ts
const client = axios.create({ baseURL: "/api/v1" });
// request interceptor: token attach
// response interceptor: 401 → refresh flow (single-flight mutex)
```

### AuthContext

```ts
interface AuthUser { id: string; email: string; full_name: string; role: UserRole }
interface AuthContextValue {
  user: AuthUser | null;
  isLoading: boolean;
  login: (email, password) => Promise<void>;
  register: (...) => Promise<void>;
  logout: () => void;
}
```

- App load par: stored token hai to `/auth/me` call karke user hydrate karo.
- Tokens: `localStorage` (`tms_access_token`, `tms_refresh_token`) — Phase 1; README mein
  security tradeoff note.

---

## 5. UI/UX Guidelines

- **Design system**: shadcn/ui default theme; primary color ek distinctive choose karo
  (portfolio personality — e.g. deep indigo/slate).
- Density: compact tables, consistent `text-sm` for tables, `text-base` for forms.
- Feedback: `sonner` toast lib — har mutation par success/error toast.
- Loading states: skeletons (table rows, detail page) — spinners sirf buttons mein.
- Empty states: illustrations + CTA ("No tickets yet — Create your first ticket").
- Responsive: mobile-first; sidebar → sheet on < md; table → cards on < md.
- Accessibility: form labels, focus rings (default), keyboard nav for dialogs.

---

## 6. TypeScript Types (`types/api.ts`)

Backend schemas ka mirror:

```ts
export type UserRole = "admin" | "agent" | "customer";
export type TicketStatus = "open" | "in_progress" | "resolved" | "closed";
export type TicketPriority = "low" | "medium" | "high" | "urgent";

export interface UserBrief { id: string; full_name: string; email: string }
export interface Category { id: string; name: string; slug: string; is_active: boolean }
export interface Ticket {
  id: string;
  ticket_number: string;
  title: string;
  description: string;
  status: TicketStatus;
  priority: TicketPriority;
  category: Category;
  reporter: UserBrief;
  assigned_agent: UserBrief | null;
  sla_due_at: string | null;
  is_overdue: boolean;
  comment_count: number;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  closed_at: string | null;
}
export interface Paginated<T> { items: T[]; total: number; page: number; page_size: number; pages: number }
// ... Comment, Notification, UserDetail, DashboardStats etc.
```

**Rule:** backend schema change → yeh file update (Phase 2: OpenAPI codegen se automate —
`openapi-typescript` — stretch goal).

---

## 7. Testing (Phase 2)

- Vitest + React Testing Library: form validation, StatusBadge mapping, ProtectedRoute behavior.
- MSW (Mock Service Worker) se API mocking for hook tests.
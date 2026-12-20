// Mirrors backend Pydantic schemas (docs/06 §6)

export type UserRole = "admin" | "agent" | "customer";
export type TicketStatus = "open" | "in_progress" | "resolved" | "closed";
export type TicketPriority = "low" | "medium" | "high" | "urgent";

export interface UserBrief {
  id: string;
  full_name: string;
  email: string;
}

export interface UserRead extends UserBrief {
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: UserRead;
}

export interface Category {
  id: string;
  name: string;
  slug: string;
  description?: string | null;
  is_active: boolean;
}

export interface StatusHistoryEntry {
  id: string;
  from_status: TicketStatus | null;
  to_status: TicketStatus | null;
  note: string | null;
  created_at: string;
}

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
  first_response_at: string | null;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  closed_at: string | null;
  ai_category_suggestion: string | null;
  ai_priority_suggestion: string | null;
  status_history?: StatusHistoryEntry[];
}

export interface Comment {
  id: string;
  ticket_id: string;
  author: UserBrief;
  body: string;
  is_internal: boolean;
  created_at: string;
  updated_at: string;
}

export interface AgentBrief extends UserBrief {
  open_ticket_count: number;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface TicketFilters {
  status?: TicketStatus;
  priority?: TicketPriority;
  category_id?: string;
  assigned_agent_id?: string; // uuid | "me" | "unassigned"
  search?: string;
  sort?: string;
  page?: number;
  page_size?: number;
}

export const STATUS_LABELS: Record<TicketStatus, string> = {
  open: "Open",
  in_progress: "In Progress",
  resolved: "Resolved",
  closed: "Closed",
};

export const PRIORITY_LABELS: Record<TicketPriority, string> = {
  low: "Low",
  medium: "Medium",
  high: "High",
  urgent: "Urgent",
};

// Valid status transitions per role (mirrors backend rules)
export function allowedTransitions(
  status: TicketStatus,
  role: UserRole,
  isReporter: boolean,
  isAssignee: boolean,
): TicketStatus[] {
  const map: Record<TicketStatus, TicketStatus[]> = {
    open: ["in_progress", "resolved"],
    in_progress: ["resolved", "open"],
    resolved: ["closed", "in_progress"],
    closed: ["open"],
  };
  const valid = map[status];
  if (role === "admin") return valid;
  if (role === "agent") {
    if (!isAssignee) return [];
    if (status === "closed") return [];
    return valid.filter((s) => s !== "closed" || true);
  }
  // customer
  if (!isReporter) return [];
  if (status === "resolved") return ["closed"];
  if (status === "closed") return ["open"];
  return [];
}
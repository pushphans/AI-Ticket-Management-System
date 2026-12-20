import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Plus, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { PriorityBadge, StatusBadge } from "@/components/tickets/badges";
import { SlaIndicator } from "@/components/tickets/SlaIndicator";
import { useAuth } from "@/hooks/useAuth";
import { useCategories, useTickets } from "@/hooks/useTickets";
import type { TicketFilters, TicketPriority, TicketStatus } from "@/types/api";

const ALL = "all";

export function TicketListPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [searchInput, setSearchInput] = useState(searchParams.get("search") ?? "");

  const status = (searchParams.get("status") ?? ALL) as TicketStatus | typeof ALL;
  const priority = (searchParams.get("priority") ?? ALL) as TicketPriority | typeof ALL;
  const categoryId = searchParams.get("category_id") ?? ALL;
  const assignee = searchParams.get("assignee") ?? ALL;
  const page = Number(searchParams.get("page") ?? 1);

  const { data: categories } = useCategories();

  const filters: TicketFilters = {
    status: status === ALL ? undefined : status,
    priority: priority === ALL ? undefined : priority,
    category_id: categoryId === ALL ? undefined : categoryId,
    assigned_agent_id:
      assignee === ALL ? undefined : assignee,
    search: searchInput || undefined,
    page,
    page_size: 20,
  };
  const { data, isLoading } = useTickets(filters);

  // debounce search into URL
  useEffect(() => {
    const t = setTimeout(() => {
      setSearchParams(
        (prev) => {
          const next = new URLSearchParams(prev);
          if (searchInput) next.set("search", searchInput);
          else next.delete("search");
          next.set("page", "1");
          return next;
        },
        { replace: true },
      );
    }, 300);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchInput]);

  const setParam = (key: string, value: string) => {
    setSearchParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        if (value === ALL || !value) next.delete(key);
        else next.set(key, value);
        next.set("page", "1");
        return next;
      },
      { replace: true },
    );
  };

  const isStaff = user?.role === "admin" || user?.role === "agent";

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Tickets</h1>
        <Button asChild>
          <Link to="/tickets/new">
            <Plus className="size-4 mr-1" /> New Ticket
          </Link>
        </Button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative">
          <Search className="absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
          <Input
            placeholder="Search tickets…"
            className="w-64 pl-8"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
          />
        </div>
        <Select value={status} onValueChange={(v) => setParam("status", v)}>
          <SelectTrigger className="w-36">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All statuses</SelectItem>
            <SelectItem value="open">Open</SelectItem>
            <SelectItem value="in_progress">In Progress</SelectItem>
            <SelectItem value="resolved">Resolved</SelectItem>
            <SelectItem value="closed">Closed</SelectItem>
          </SelectContent>
        </Select>
        <Select value={priority} onValueChange={(v) => setParam("priority", v)}>
          <SelectTrigger className="w-32">
            <SelectValue placeholder="Priority" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All priorities</SelectItem>
            <SelectItem value="low">Low</SelectItem>
            <SelectItem value="medium">Medium</SelectItem>
            <SelectItem value="high">High</SelectItem>
            <SelectItem value="urgent">Urgent</SelectItem>
          </SelectContent>
        </Select>
        <Select value={categoryId} onValueChange={(v) => setParam("category_id", v)}>
          <SelectTrigger className="w-44">
            <SelectValue placeholder="Category" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All categories</SelectItem>
            {categories?.items.map((c) => (
              <SelectItem key={c.id} value={c.id}>
                {c.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        {isStaff && (
          <Select value={assignee} onValueChange={(v) => setParam("assignee", v)}>
            <SelectTrigger className="w-40">
              <SelectValue placeholder="Assignee" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={ALL}>All tickets</SelectItem>
              <SelectItem value="me">Assigned to me</SelectItem>
              <SelectItem value="unassigned">Unassigned</SelectItem>
            </SelectContent>
          </Select>
        )}
      </div>

      {/* Table */}
      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>#</TableHead>
              <TableHead>Title</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Priority</TableHead>
              <TableHead>Category</TableHead>
              <TableHead>Assignee</TableHead>
              <TableHead>SLA</TableHead>
              <TableHead>Created</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading && (
              <TableRow>
                <TableCell colSpan={8} className="py-8 text-center text-muted-foreground">
                  Loading…
                </TableCell>
              </TableRow>
            )}
            {!isLoading && data?.items.length === 0 && (
              <TableRow>
                <TableCell colSpan={8} className="py-8 text-center text-muted-foreground">
                  No tickets match these filters.
                </TableCell>
              </TableRow>
            )}
            {data?.items.map((t) => (
              <TableRow
                key={t.id}
                className="cursor-pointer"
                onClick={() => navigate(`/tickets/${t.id}`)}
              >
                <TableCell className="font-mono text-xs">{t.ticket_number}</TableCell>
                  <TableCell className="max-w-64 truncate font-medium">{t.title}</TableCell>
                  <TableCell>
                    <StatusBadge status={t.status} />
                  </TableCell>
                  <TableCell>
                    <PriorityBadge priority={t.priority} />
                  </TableCell>
                  <TableCell className="text-sm">{t.category.name}</TableCell>
                  <TableCell className="text-sm">
                    {t.assigned_agent?.full_name ?? (
                      <span className="text-muted-foreground">Unassigned</span>
                    )}
                  </TableCell>
                  <TableCell>
                    <SlaIndicator slaDueAt={t.sla_due_at} isOverdue={t.is_overdue} />
                  </TableCell>
                <TableCell className="text-xs text-muted-foreground">
                  {new Date(t.created_at).toLocaleDateString()}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>

      {/* Pagination */}
      {data && data.pages > 1 && (
        <div className="flex items-center justify-between text-sm">
          <span className="text-muted-foreground">
            {data.total} tickets · page {data.page} of {data.pages}
          </span>
          <div className="gap-2 flex">
            <Button
              variant="outline"
              size="sm"
              disabled={data.page <= 1}
              onClick={() => setParam("page", String(data.page - 1))}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={data.page >= data.pages}
              onClick={() => setParam("page", String(data.page + 1))}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
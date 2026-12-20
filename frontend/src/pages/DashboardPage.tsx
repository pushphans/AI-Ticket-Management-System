import { Link } from "react-router-dom";
import { AlertTriangle, Clock, CheckCircle2, Inbox } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/tickets/badges";
import { useAuth } from "@/hooks/useAuth";
import { useTickets } from "@/hooks/useTickets";
import type { TicketFilters } from "@/types/api";

function StatCard({
  label,
  value,
  icon: Icon,
  accent,
}: {
  label: string;
  value: number | string;
  icon: React.ElementType;
  accent?: string;
}) {
  return (
    <Card>
      <CardContent className="flex items-center gap-4 pt-6">
        <div className={`rounded-md p-2 ${accent ?? "bg-muted"}`}>
          <Icon className="size-5" />
        </div>
        <div>
          <p className="text-2xl font-semibold">{value}</p>
          <p className="text-xs text-muted-foreground">{label}</p>
        </div>
      </CardContent>
    </Card>
  );
}

export function DashboardPage() {
  const { user } = useAuth();

  const filters: TicketFilters =
    user?.role === "customer" ? { page_size: 100 } : { page_size: 100 };
  const { data } = useTickets(filters);

  if (!user || !data) {
    return <div className="py-12 text-center text-muted-foreground">Loading…</div>;
  }

  const items = data.items;
  const open = items.filter((t) => t.status === "open").length;
  const inProgress = items.filter((t) => t.status === "in_progress").length;
  const resolved = items.filter((t) => t.status === "resolved").length;
  const overdue = items.filter((t) => t.is_overdue).length;

  const greeting =
    user.role === "customer"
      ? "Your tickets"
      : user.role === "agent"
        ? "Ticket queue"
        : "All tickets";

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Welcome, {user.full_name.split(" ")[0]}</h1>
          <p className="text-sm text-muted-foreground capitalize">{user.role} workspace</p>
        </div>
        <Button asChild>
          <Link to="/tickets/new">New Ticket</Link>
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Open" value={open} icon={Inbox} accent="bg-blue-100 text-blue-700" />
        <StatCard
          label="In Progress"
          value={inProgress}
          icon={Clock}
          accent="bg-amber-100 text-amber-700"
        />
        <StatCard
          label="Resolved"
          value={resolved}
          icon={CheckCircle2}
          accent="bg-emerald-100 text-emerald-700"
        />
        <StatCard
          label="SLA breached"
          value={overdue}
          icon={AlertTriangle}
          accent="bg-red-100 text-red-700"
        />
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-base">{greeting}</CardTitle>
          <Button variant="ghost" size="sm" asChild>
            <Link to="/tickets">View all</Link>
          </Button>
        </CardHeader>
        <CardContent>
          {items.length === 0 ? (
            <p className="py-6 text-center text-sm text-muted-foreground">
              Nothing here yet. Create your first ticket to get started.
            </p>
          ) : (
            <ul className="divide-y">
              {items.slice(0, 8).map((t) => (
                <li key={t.id}>
                  <Link
                    to={`/tickets/${t.id}`}
                    className="flex items-center gap-3 py-3 text-sm hover:bg-muted/50 -mx-2 px-2 rounded-md"
                  >
                    <span className="font-mono text-xs text-muted-foreground">
                      {t.ticket_number}
                    </span>
                    <span className="flex-1 truncate font-medium">{t.title}</span>
                    <StatusBadge status={t.status} />
                    {t.is_overdue && (
                      <span className="text-xs font-medium text-red-600">SLA breached</span>
                    )}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
import { Link } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Clock, Inbox, Users } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { StatusBadge } from "@/components/tickets/badges";
import { useAuth } from "@/hooks/useAuth";
import { useDashboard } from "@/hooks/useDashboard";
import { useTickets } from "@/hooks/useTickets";
import { PRIORITY_LABELS, STATUS_LABELS } from "@/types/api";

const STATUS_COLORS: Record<string, string> = {
  open: "#3b82f6",
  in_progress: "#f59e0b",
  resolved: "#10b981",
  closed: "#9ca3af",
};

const PRIORITY_COLORS: Record<string, string> = {
  low: "#9ca3af",
  medium: "#38bdf8",
  high: "#fb923c",
  urgent: "#ef4444",
};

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

function RecentTickets() {
  const { user } = useAuth();
  const { data } = useTickets({ page_size: 100 });
  if (!data) return null;

  const items = data.items;
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="text-base">
          {user?.role === "customer" ? "Your tickets" : "Recent tickets"}
        </CardTitle>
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
                  className="-mx-2 flex items-center gap-3 rounded-md px-2 py-3 text-sm hover:bg-muted/50"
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
  );
}

export function DashboardPage() {
  const { user } = useAuth();
  const { admin, agent, customer } = useDashboard();

  if (!user) {
    return <div className="py-12 text-center text-muted-foreground">Loading…</div>;
  }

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

      {/* ------- ADMIN ------- */}
      {user.role === "admin" && admin.data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Total tickets"
              value={admin.data.totals.all}
              icon={Inbox}
              accent="bg-blue-100 text-blue-700"
            />
            <StatCard
              label="Open"
              value={admin.data.by_status.open ?? 0}
              icon={Clock}
              accent="bg-amber-100 text-amber-700"
            />
            <StatCard
              label="Unassigned (active)"
              value={admin.data.totals.unassigned_active}
              icon={AlertTriangle}
              accent="bg-red-100 text-red-700"
            />
            <StatCard
              label="Resolved + Closed"
              value={
                (admin.data.by_status.resolved ?? 0) + (admin.data.by_status.closed ?? 0)
              }
              icon={CheckCircle2}
              accent="bg-emerald-100 text-emerald-700"
            />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Tickets by status</CardTitle>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={Object.entries(admin.data.by_status).map(([k, v]) => ({
                        name: STATUS_LABELS[k as keyof typeof STATUS_LABELS],
                        value: v,
                        fill: STATUS_COLORS[k],
                      }))}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={50}
                      outerRadius={80}
                      paddingAngle={2}
                    >
                      {Object.entries(admin.data.by_status).map(([k]) => (
                        <Cell key={k} fill={STATUS_COLORS[k]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Tickets by priority</CardTitle>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={Object.entries(admin.data.by_priority).map(([k, v]) => ({
                      name: PRIORITY_LABELS[k as keyof typeof PRIORITY_LABELS],
                      count: v,
                      fill: PRIORITY_COLORS[k],
                    }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="name" fontSize={12} />
                    <YAxis allowDecimals={false} fontSize={12} />
                    <Tooltip />
                    <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                      {Object.entries(admin.data.by_priority).map(([k]) => (
                        <Cell key={k} fill={PRIORITY_COLORS[k]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">By category</CardTitle>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={admin.data.by_category} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                    <XAxis type="number" allowDecimals={false} fontSize={12} />
                    <YAxis type="category" dataKey="name" width={130} fontSize={11} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#6366f1" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Agent workload (active tickets)</CardTitle>
              </CardHeader>
              <CardContent>
                {admin.data.agent_workload.length === 0 ? (
                  <p className="py-6 text-center text-sm text-muted-foreground">
                    No active assignments.
                  </p>
                ) : (
                  <ul className="divide-y text-sm">
                    {admin.data.agent_workload.map((w) => (
                      <li key={w.name} className="flex items-center justify-between py-2">
                        <span className="flex items-center gap-2">
                          <Users className="size-4 text-muted-foreground" />
                          {w.name}
                        </span>
                        <span className="font-medium">{w.count}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </div>
        </>
      )}

      {/* ------- AGENT ------- */}
      {user.role === "agent" && agent.data && (
        <div className="grid gap-4 sm:grid-cols-3">
          <StatCard
            label="Assigned to me (active)"
            value={agent.data.assigned_open}
            icon={Inbox}
            accent="bg-blue-100 text-blue-700"
          />
          <StatCard
            label="Unassigned queue"
            value={agent.data.unassigned_open}
            icon={Clock}
            accent="bg-amber-100 text-amber-700"
          />
          <StatCard
            label="Resolved by me (total)"
            value={agent.data.resolved_total}
            icon={CheckCircle2}
            accent="bg-emerald-100 text-emerald-700"
          />
        </div>
      )}

      {/* ------- CUSTOMER ------- */}
      {user.role === "customer" && customer.data && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Open"
            value={customer.data.by_status.open ?? 0}
            icon={Inbox}
            accent="bg-blue-100 text-blue-700"
          />
          <StatCard
            label="In Progress"
            value={customer.data.by_status.in_progress ?? 0}
            icon={Clock}
            accent="bg-amber-100 text-amber-700"
          />
          <StatCard
            label="Resolved"
            value={customer.data.by_status.resolved ?? 0}
            icon={CheckCircle2}
            accent="bg-emerald-100 text-emerald-700"
          />
          <StatCard
            label="Total tickets"
            value={customer.data.total}
            icon={AlertTriangle}
          />
        </div>
      )}

      <RecentTickets />
    </div>
  );
}
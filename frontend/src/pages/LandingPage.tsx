import { useState } from "react";
import { Link } from "react-router-dom";
import {
  CheckCircle2,
  Clock,
  FileText,
  Inbox,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
  Ticket,
  Users,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { PriorityBadge, StatusBadge } from "@/components/tickets/badges";
import { useAuth } from "@/hooks/useAuth";
import type { TicketPriority, TicketStatus } from "@/types/api";

const WORKFLOW_STEPS: {
  status: TicketStatus;
  title: string;
  description: string;
}[] = [
  {
    status: "open",
    title: "Logged and queued",
    description:
      "Each ticket receives a sequential ID, an SLA deadline from its priority, and background AI classification.",
  },
  {
    status: "in_progress",
    title: "Claimed and investigated",
    description:
      "Agents self-claim from the queue or receive admin assignment, logging internal notes separately from customer replies.",
  },
  {
    status: "resolved",
    title: "Fix delivered",
    description:
      "Resolution timestamps are recorded automatically and customers are notified in-app.",
  },
  {
    status: "closed",
    title: "Confirmed and archived",
    description:
      "If a customer replies on a closed ticket, the workflow reopens it automatically with full history.",
  },
];

const AI_FEATURES = [
  {
    icon: Sparkles,
    title: "Auto-classification",
    description:
      "Runs in the background right after a ticket is created. Suggests category and priority for staff to apply or dismiss in one click.",
  },
  {
    icon: MessageSquareText,
    title: "Draft replies",
    description:
      "Prepares a helpful first-response draft inside the comment box so assigned agents can edit and send without starting from scratch.",
  },
  {
    icon: FileText,
    title: "Thread summarization",
    description:
      "Distills long ticket conversations into a concise 2–3 sentence summary inside the ticket detail sidebar.",
  },
];

const ROLES = [
  {
    name: "Customer",
    icon: Inbox,
    items: [
      "Self-register and submit support requests",
      "Track status and SLA deadlines on own tickets",
      "Reply to staff without seeing internal notes",
      "Reopen closed tickets if the issue persists",
    ],
  },
  {
    name: "Agent",
    icon: CheckCircle2,
    items: [
      "View all tickets and claim from unassigned queue",
      "Update ticket status and add internal staff notes",
      "Generate AI draft replies and thread summaries",
      "Review personal assigned queue counts",
    ],
  },
  {
    name: "Admin",
    icon: ShieldCheck,
    items: [
      "Monitor status, priority, and category analytics",
      "Track active workload across every agent",
      "Manage user accounts, roles, and active states",
      "Create and maintain helpdesk categories",
    ],
  },
];

function InteractiveTicketPreview() {
  const [applied, setApplied] = useState(false);
  const [dismissed, setDismissed] = useState(false);
  const [showSummary, setShowSummary] = useState(false);
  const [showDraft, setShowDraft] = useState(false);

  const category = applied ? "Network" : "Other";
  const priority: TicketPriority = applied ? "urgent" : "medium";

  const resetPreview = () => {
    setApplied(false);
    setDismissed(false);
    setShowSummary(false);
    setShowDraft(false);
  };

  return (
    <Card className="bg-background">
      <CardHeader className="border-b pb-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs text-muted-foreground">TMS-000142</span>
            <StatusBadge status="open" />
            <PriorityBadge priority={priority} />
          </div>
          <span className="flex items-center gap-1 text-xs text-muted-foreground">
            <Clock className="size-3.5" />
            SLA due in 3h 40m
          </span>
        </div>
        <CardTitle className="pt-2 text-base leading-snug">
          VPN disconnects every 5 minutes after macOS update
        </CardTitle>
        <p className="text-xs text-muted-foreground">
          Category: <span className="font-medium text-foreground">{category}</span> · Reported by
          Priya Nair
        </p>
      </CardHeader>

      <CardContent className="space-y-4 pt-4 text-sm">
        <p className="leading-relaxed text-muted-foreground">
          Since updating to the latest macOS patch this morning, Cisco AnyConnect drops every few
          minutes and I cannot reach the staging database.
        </p>

        {/* AI Suggestion Banner (matches TicketDetailPage behavior) */}
        {!applied && !dismissed && (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border bg-muted/40 px-3 py-2.5">
            <div className="flex items-center gap-2 text-xs">
              <Sparkles className="size-4 shrink-0 text-foreground" />
              <span>
                AI suggests <strong className="font-medium">Network</strong> and{" "}
                <strong className="font-medium">Urgent</strong> priority.
              </span>
            </div>
            <div className="flex items-center gap-1.5">
              <Button size="sm" className="h-7 px-2.5 text-xs" onClick={() => setApplied(true)}>
                Apply
              </Button>
              <Button
                size="sm"
                variant="ghost"
                className="h-7 px-2 text-xs"
                onClick={() => setDismissed(true)}
              >
                Dismiss
              </Button>
            </div>
          </div>
        )}

        {(applied || dismissed) && (
          <div className="flex items-center justify-between rounded-md border bg-muted/30 px-3 py-2 text-xs text-muted-foreground">
            <span>
              {applied
                ? "Applied suggestion: Network, Urgent priority."
                : "Suggestion dismissed. Ticket unchanged."}
            </span>
            <button
              type="button"
              onClick={resetPreview}
              className="underline underline-offset-4 hover:text-foreground"
            >
              Reset
            </button>
          </div>
        )}

        {/* AI Action Controls */}
        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="h-8 gap-1.5 text-xs"
            onClick={() => setShowSummary((v) => !v)}
          >
            <FileText className="size-3.5" />
            {showSummary ? "Hide summary" : "Summarize"}
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="h-8 gap-1.5 text-xs"
            onClick={() => setShowDraft((v) => !v)}
          >
            <MessageSquareText className="size-3.5" />
            {showDraft ? "Hide draft" : "Draft with AI"}
          </Button>
        </div>

        {showSummary && (
          <div className="rounded-md border bg-muted/30 p-3 text-xs leading-relaxed">
            <p className="mb-1 font-medium text-foreground">Summary</p>
            <p className="text-muted-foreground">
              Open network issue affecting staging DB access after a macOS update. VPN drops every
              5 minutes; no agent replies yet.
            </p>
          </div>
        )}

        {showDraft && (
          <div className="rounded-md border bg-muted/30 p-3 text-xs leading-relaxed">
            <p className="mb-1 font-medium text-foreground">Draft reply (editable before send)</p>
            <p className="text-muted-foreground">
              Hi Priya, I am picking this up now. Could you confirm your AnyConnect client version
              and whether this happens on both office Wi-Fi and mobile hotspot?
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      {/* Topbar — matches AppShell height, border, and brand mark */}
      <header className="sticky top-0 z-20 border-b bg-background/95 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 md:px-6">
          <Link to="/" className="flex items-center gap-2 font-semibold">
            <Ticket className="size-5" />
            <span>AI TMS</span>
          </Link>

          <nav className="hidden items-center gap-6 text-sm text-muted-foreground md:flex">
            <a href="#workflow" className="transition-colors hover:text-foreground">
              Workflow
            </a>
            <a href="#ai" className="transition-colors hover:text-foreground">
              AI assistant
            </a>
            <a href="#roles" className="transition-colors hover:text-foreground">
              Roles
            </a>
          </nav>

          <div className="flex items-center gap-2">
            {user ? (
              <Button size="sm" asChild>
                <Link to="/dashboard">Open workspace</Link>
              </Button>
            ) : (
              <>
                <Button variant="ghost" size="sm" asChild>
                  <Link to="/login">Sign in</Link>
                </Button>
                <Button size="sm" asChild>
                  <Link to="/register">Create account</Link>
                </Button>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* Hero */}
        <section className="border-b bg-muted/30">
          <div className="mx-auto grid max-w-6xl gap-10 px-4 py-14 md:grid-cols-12 md:items-center md:px-6 md:py-20">
            <div className="space-y-5 md:col-span-6">
              <h1 className="max-w-xl text-3xl font-semibold tracking-tight sm:text-4xl">
                IT helpdesk tickets, triaged and resolved without the clutter.
              </h1>
              <p className="max-w-lg text-base leading-relaxed text-muted-foreground">
                AI TMS gives customers, agents, and admins one workspace to log requests, enforce
                status workflows, track SLAs, and use human-in-the-loop AI suggestions.
              </p>
              <div className="flex flex-wrap items-center gap-3 pt-1">
                {user ? (
                  <>
                    <Button asChild>
                      <Link to="/dashboard">Open workspace</Link>
                    </Button>
                    <Button variant="outline" asChild>
                      <Link to="/tickets">View tickets</Link>
                    </Button>
                  </>
                ) : (
                  <>
                    <Button asChild>
                      <Link to="/register">Create account</Link>
                    </Button>
                    <Button variant="outline" asChild>
                      <Link to="/login">Sign in</Link>
                    </Button>
                  </>
                )}
              </div>
              <p className="text-xs text-muted-foreground">
                Try the interactive ticket preview to apply suggestions, summarize, or draft a
                reply.
              </p>
            </div>

            <div className="md:col-span-6">
              <InteractiveTicketPreview />
            </div>
          </div>
        </section>

        {/* Workflow Sequence */}
        <section id="workflow" className="mx-auto max-w-6xl px-4 py-14 md:px-6 md:py-16">
          <div className="mb-8 max-w-xl space-y-2">
            <h2 className="text-xl font-semibold tracking-tight">
              A server-enforced ticket lifecycle
            </h2>
            <p className="text-sm text-muted-foreground">
              Every state transition is validated by the backend service layer and written to an
              audit trail so tickets never slip into invalid states.
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {WORKFLOW_STEPS.map((step, index) => (
              <Card key={step.status} className="bg-background">
                <CardContent className="space-y-3 pt-6">
                  <div className="flex items-center justify-between">
                    <StatusBadge status={step.status} />
                    <span className="font-mono text-xs text-muted-foreground">
                      0{index + 1}
                    </span>
                  </div>
                  <h3 className="text-sm font-semibold">{step.title}</h3>
                  <p className="text-xs leading-relaxed text-muted-foreground">
                    {step.description}
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        {/* AI Assistant */}
        <section id="ai" className="border-y bg-muted/30">
          <div className="mx-auto max-w-6xl px-4 py-14 md:px-6 md:py-16">
            <div className="mb-8 flex flex-col justify-between gap-4 md:flex-row md:items-end">
              <div className="max-w-xl space-y-2">
                <h2 className="text-xl font-semibold tracking-tight">
                  Human-in-the-loop AI assistance
                </h2>
                <p className="text-sm text-muted-foreground">
                  The AI assistant suggests rather than acts. Staff approve every category update,
                  edit every drafted reply, and keep moving even if the external model is offline.
                </p>
              </div>
              <p className="text-xs text-muted-foreground">
                Pluggable providers: NVIDIA NIM, OpenAI, or deterministic heuristic fallback
              </p>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              {AI_FEATURES.map((feature) => (
                <Card key={feature.title} className="bg-background">
                  <CardContent className="space-y-3 pt-6">
                    <div className="inline-flex rounded-md bg-muted p-2">
                      <feature.icon className="size-4" />
                    </div>
                    <h3 className="text-sm font-semibold">{feature.title}</h3>
                    <p className="text-xs leading-relaxed text-muted-foreground">
                      {feature.description}
                    </p>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        </section>

        {/* Roles */}
        <section id="roles" className="mx-auto max-w-6xl px-4 py-14 md:px-6 md:py-16">
          <div className="mb-8 max-w-xl space-y-2">
            <h2 className="text-xl font-semibold tracking-tight">
              Separate workspaces for every role
            </h2>
            <p className="text-sm text-muted-foreground">
              JWT-backed role access controls scope ticket visibility, internal notes, and analytics
              dashboards across customers, agents, and administrators.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            {ROLES.map((role) => (
              <Card key={role.name} className="bg-background">
                <CardHeader className="pb-3">
                  <CardTitle className="flex items-center gap-2 text-base">
                    <role.icon className="size-4 text-muted-foreground" />
                    {role.name}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ul className="space-y-2 text-xs text-muted-foreground">
                    {role.items.map((item) => (
                      <li key={item} className="flex items-start gap-2 leading-relaxed">
                        <span className="mt-1.5 size-1 shrink-0 rounded-full bg-foreground/60" />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Snapshot bar mirroring DashboardPage stat strip */}
          <div className="mt-8 grid gap-4 rounded-lg border bg-muted/30 p-5 sm:grid-cols-3">
            <div className="flex items-center gap-3">
              <div className="rounded-md bg-blue-100 p-2 text-blue-700">
                <Inbox className="size-4" />
              </div>
              <div>
                <p className="text-sm font-semibold">URL-synced filters</p>
                <p className="text-xs text-muted-foreground">
                  Shareable queue views by status, priority, and assignee
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="rounded-md bg-amber-100 p-2 text-amber-700">
                <Clock className="size-4" />
              </div>
              <div>
                <p className="text-sm font-semibold">Automatic SLA tracking</p>
                <p className="text-xs text-muted-foreground">
                  Priority-based deadlines with overdue indicators
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="rounded-md bg-emerald-100 p-2 text-emerald-700">
                <Users className="size-4" />
              </div>
              <div>
                <p className="text-sm font-semibold">Live workload charts</p>
                <p className="text-xs text-muted-foreground">
                  Admin breakdown by status, category, and agent
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Bottom CTA */}
        <section className="border-t bg-muted/30">
          <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-4 px-4 py-12 sm:flex-row sm:items-center md:px-6">
            <div className="space-y-1">
              <h2 className="text-lg font-semibold">Ready to open the helpdesk?</h2>
              <p className="text-sm text-muted-foreground">
                Create a customer account to submit your first ticket or sign in to an existing
                workspace.
              </p>
            </div>
            <div className="flex items-center gap-2">
              {user ? (
                <Button asChild>
                  <Link to="/dashboard">Open workspace</Link>
                </Button>
              ) : (
                <>
                  <Button variant="outline" asChild>
                    <Link to="/login">Sign in</Link>
                  </Button>
                  <Button asChild>
                    <Link to="/register">Create account</Link>
                  </Button>
                </>
              )}
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t bg-background">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-2 px-4 py-5 text-xs text-muted-foreground sm:flex-row sm:items-center md:px-6">
          <div className="flex items-center gap-2 font-medium text-foreground">
            <Ticket className="size-4" />
            <span>AI TMS</span>
          </div>
          <p>FastAPI, React TypeScript, and PostgreSQL IT Helpdesk</p>
        </div>
      </footer>
    </div>
  );
}

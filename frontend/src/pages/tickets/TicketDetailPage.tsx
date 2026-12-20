import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Lock, Sparkles, Wand2 } from "lucide-react";
import { formatDistanceToNow } from "date-fns";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Textarea } from "@/components/ui/textarea";
import { PriorityBadge, StatusBadge } from "@/components/tickets/badges";
import { SlaIndicator } from "@/components/tickets/SlaIndicator";
import { apiError } from "@/api/client";
import { useAuth } from "@/hooks/useAuth";
import {
  allowedTransitions,
  STATUS_LABELS,
  type TicketStatus,
} from "@/types/api";
import {
  useAddComment,
  useAgents,
  useAiDraftReply,
  useAiSummarize,
  useAssign,
  useCategories,
  useTicket,
  useTicketComments,
  useUpdateStatus,
  useUpdateTicket,
} from "@/hooks/useTickets";
import type { TicketPriority } from "@/types/api";

export function TicketDetailPage() {
  const { id = "" } = useParams();
  const { user } = useAuth();
  const { data: ticket, isLoading } = useTicket(id);
  const { data: comments } = useTicketComments(id);
  const { data: agents } = useAgents();
  const updateStatus = useUpdateStatus(id);
  const assign = useAssign(id);
  const addComment = useAddComment(id);
  const updateTicket = useUpdateTicket(id);
  const aiSummarize = useAiSummarize(id);
  const aiDraft = useAiDraftReply(id);
  const { data: categories } = useCategories();

  const [commentBody, setCommentBody] = useState("");
  const [isInternal, setIsInternal] = useState(false);
  const [summary, setSummary] = useState<string | null>(null);

  if (isLoading || !ticket || !user) {
    return <div className="py-12 text-center text-muted-foreground">Loading…</div>;
  }

  const isReporter = ticket.reporter.id === user.id;
  const isAssignee = ticket.assigned_agent?.id === user.id;
  const isStaff = user.role === "admin" || user.role === "agent";
  const transitions = allowedTransitions(ticket.status, user.role, isReporter, isAssignee);

  const onStatusChange = async (next: TicketStatus) => {
    try {
      await updateStatus.mutateAsync({ status: next });
      toast.success(`Status changed to ${STATUS_LABELS[next]}`);
    } catch (err) {
      toast.error(apiError(err));
    }
  };

  const onAssign = async (agentId: string) => {
    try {
      await assign.mutateAsync(agentId === "none" ? null : agentId);
      toast.success(agentId === "none" ? "Ticket unassigned" : "Ticket assigned");
    } catch (err) {
      toast.error(apiError(err));
    }
  };

  const onAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!commentBody.trim()) return;
    try {
      await addComment.mutateAsync({ body: commentBody.trim(), isInternal });
      setCommentBody("");
      setIsInternal(false);
    } catch (err) {
      toast.error(apiError(err));
    }
  };

  const hasAiSuggestion =
    isStaff &&
    (ticket.ai_category_suggestion !== null || ticket.ai_priority_suggestion !== null);

  const applyAiSuggestion = async () => {
    const catId = categories?.items.find(
      (c) => c.name === ticket.ai_category_suggestion,
    )?.id;
    try {
      await updateTicket.mutateAsync({
        ...(catId ? { category_id: catId } : {}),
        ...(ticket.ai_priority_suggestion
          ? { priority: ticket.ai_priority_suggestion as TicketPriority }
          : {}),
      });
      toast.success("AI suggestion applied");
    } catch (err) {
      toast.error(apiError(err));
    }
  };

  const dismissAiSuggestion = async () => {
    try {
      await updateTicket.mutateAsync({ clear_ai_suggestions: true });
    } catch (err) {
      toast.error(apiError(err));
    }
  };

  const onSummarize = async () => {
    try {
      const result = await aiSummarize.mutateAsync();
      setSummary(result.summary);
    } catch (err) {
      toast.error(apiError(err));
    }
  };

  const onDraftReply = async () => {
    try {
      const result = await aiDraft.mutateAsync();
      setCommentBody(result.draft);
      setIsInternal(false);
      toast.info("Draft inserted — edit before sending");
    } catch (err) {
      toast.error(apiError(err));
    }
  };

  const canComment =
    !(ticket.status === "closed" && !isReporter) && !(ticket.status === "closed" && isReporter && false);

  return (
    <div className="space-y-4">
      <div className="flex items-start gap-3">
        <Button variant="ghost" size="icon" asChild>
          <Link to="/tickets">
            <ArrowLeft className="size-4" />
          </Link>
        </Button>
        <div className="flex-1">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <span className="font-mono">{ticket.ticket_number}</span>
            <span>·</span>
            <span>opened {formatDistanceToNow(new Date(ticket.created_at), { addSuffix: true })}</span>
          </div>
          <h1 className="text-xl font-semibold">{ticket.title}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <StatusBadge status={ticket.status} />
            <PriorityBadge priority={ticket.priority} />
            {ticket.is_overdue && (
              <SlaIndicator slaDueAt={ticket.sla_due_at} isOverdue={ticket.is_overdue} />
            )}
          </div>
          {hasAiSuggestion && (
            <div className="mt-3 flex flex-wrap items-center gap-2 rounded-md border border-violet-200 bg-violet-50 px-3 py-2 text-sm dark:border-violet-900 dark:bg-violet-950">
              <Sparkles className="size-4 text-violet-600" />
              <span className="text-violet-900 dark:text-violet-100">
                AI suggests:{" "}
                {ticket.ai_category_suggestion && (
                  <strong>{ticket.ai_category_suggestion}</strong>
                )}
                {ticket.ai_category_suggestion && ticket.ai_priority_suggestion && " · "}
                {ticket.ai_priority_suggestion && (
                  <strong className="capitalize">{ticket.ai_priority_suggestion}</strong>
                )}
              </span>
              <div className="ml-auto flex gap-2">
                <Button size="sm" variant="outline" onClick={applyAiSuggestion}>
                  Apply
                </Button>
                <Button size="sm" variant="ghost" onClick={dismissAiSuggestion}>
                  Dismiss
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Main column */}
        <div className="space-y-4 lg:col-span-2">
          <Card>
            <CardContent className="pt-6">
              <p className="whitespace-pre-wrap text-sm">{ticket.description}</p>
            </CardContent>
          </Card>

          {/* AI summary (staff) */}
          {isStaff && (
            <Card>
              <CardContent className="flex items-start justify-between gap-4 pt-6">
                <div className="flex-1 text-sm">
                  {summary ? (
                    <p className="whitespace-pre-wrap">{summary}</p>
                  ) : (
                    <p className="text-muted-foreground">
                      Generate an AI summary of this ticket and its conversation.
                    </p>
                  )}
                </div>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={onSummarize}
                  disabled={aiSummarize.isPending}
                >
                  <Sparkles className="size-3.5 mr-1" />
                  {aiSummarize.isPending ? "Summarizing…" : summary ? "Re-summarize" : "Summarize"}
                </Button>
              </CardContent>
            </Card>
          )}

          {/* Comments */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                Conversation ({comments?.items.length ?? 0})
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {comments?.items.length === 0 && (
                <p className="text-sm text-muted-foreground">No comments yet.</p>
              )}
              {comments?.items.map((c) => (
                <div
                  key={c.id}
                  className={
                    c.is_internal
                      ? "rounded-md border border-amber-200 bg-amber-50 p-3 dark:border-amber-900 dark:bg-amber-950"
                      : "rounded-md border p-3"
                  }
                >
                  <div className="mb-1 flex items-center gap-2 text-xs text-muted-foreground">
                    <span className="font-medium text-foreground">{c.author.full_name}</span>
                    {c.is_internal && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-amber-800">
                        <Lock className="size-3" /> Internal note
                      </span>
                    )}
                    <span>{formatDistanceToNow(new Date(c.created_at), { addSuffix: true })}</span>
                  </div>
                  <p className="whitespace-pre-wrap text-sm">{c.body}</p>
                </div>
              ))}

              {canComment ? (
                <form onSubmit={onAddComment} className="space-y-2">
                  <Textarea
                    value={commentBody}
                    onChange={(e) => setCommentBody(e.target.value)}
                    placeholder={
                      ticket.status === "closed"
                        ? "Reopen this ticket with a comment…"
                        : "Write a comment…"
                    }
                    rows={3}
                  />
                  <div className="flex items-center justify-between">
                    {isStaff ? (
                      <label className="flex items-center gap-2 text-sm">
                        <input
                          type="checkbox"
                          checked={isInternal}
                          onChange={(e) => setIsInternal(e.target.checked)}
                          className="size-4"
                        />
                        Internal note (visible to staff only)
                      </label>
                    ) : (
                      <span />
                    )}
                    <div className="flex gap-2">
                      {isStaff && (
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          disabled={aiDraft.isPending}
                          onClick={onDraftReply}
                        >
                          <Wand2 className="size-3.5 mr-1" />
                          {aiDraft.isPending ? "Drafting…" : "Draft with AI"}
                        </Button>
                      )}
                      <Button type="submit" size="sm" disabled={addComment.isPending}>
                        {ticket.status === "closed" ? "Comment & reopen" : "Send"}
                      </Button>
                    </div>
                  </div>
                </form>
              ) : (
                <p className="text-sm text-muted-foreground">
                  This ticket is closed. Staff cannot comment on closed tickets.
                </p>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Sidebar */}
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 text-sm">
              <div className="space-y-1">
                <p className="text-xs text-muted-foreground">Category</p>
                <p>{ticket.category.name}</p>
              </div>
              <Separator />
              <div className="space-y-1">
                <p className="text-xs text-muted-foreground">Reporter</p>
                <p>{ticket.reporter.full_name}</p>
                <p className="text-xs text-muted-foreground">{ticket.reporter.email}</p>
              </div>
              <Separator />
              <div className="space-y-1">
                <p className="text-xs text-muted-foreground">SLA due</p>
                {ticket.sla_due_at ? (
                  <SlaIndicator slaDueAt={ticket.sla_due_at} isOverdue={ticket.is_overdue} />
                ) : (
                  <p>—</p>
                )}
              </div>
              {ticket.first_response_at && (
                <>
                  <Separator />
                  <div className="space-y-1">
                    <p className="text-xs text-muted-foreground">First response</p>
                    <p>
                      {formatDistanceToNow(new Date(ticket.first_response_at), {
                        addSuffix: true,
                      })}
                    </p>
                  </div>
                </>
              )}
            </CardContent>
          </Card>

          {/* Actions for staff */}
          {isStaff && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Actions</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {transitions.length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs text-muted-foreground">Change status</p>
                    <div className="flex flex-wrap gap-2">
                      {transitions.map((s) => (
                        <Button
                          key={s}
                          size="sm"
                          variant="outline"
                          disabled={updateStatus.isPending}
                          onClick={() => onStatusChange(s)}
                        >
                          {STATUS_LABELS[s]}
                        </Button>
                      ))}
                    </div>
                  </div>
                )}
                <div className="space-y-2">
                  <p className="text-xs text-muted-foreground">Assignee</p>
                  {user.role === "admin" ? (
                    <Select
                      value={ticket.assigned_agent?.id ?? "none"}
                      onValueChange={onAssign}
                      disabled={assign.isPending}
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="none">Unassigned</SelectItem>
                        {agents?.items.map((a) => (
                          <SelectItem key={a.id} value={a.id}>
                            {a.full_name} ({a.open_ticket_count} open)
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  ) : (
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={
                        assign.isPending ||
                        (isAssignee) ||
                        (ticket.assigned_agent !== null && !isAssignee)
                      }
                      onClick={() => onAssign(user.id)}
                    >
                      {isAssignee ? "Assigned to you" : "Assign to me"}
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          )}

          {/* History */}
          {ticket.status_history && ticket.status_history.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">History</CardTitle>
              </CardHeader>
              <CardContent>
                <ol className="space-y-3 text-sm">
                  {ticket.status_history.map((h) => (
                    <li key={h.id} className="text-muted-foreground">
                      {h.to_status ? (
                        <>
                          moved to <StatusBadge status={h.to_status} className="mr-1" />
                        </>
                      ) : (
                        "ticket created"
                      )}
                      {h.note && <span className="italic"> — {h.note}</span>}
                      <div className="text-xs">
                        {formatDistanceToNow(new Date(h.created_at), { addSuffix: true })}
                      </div>
                    </li>
                  ))}
                </ol>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
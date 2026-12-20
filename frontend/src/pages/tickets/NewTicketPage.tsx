import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { apiError } from "@/api/client";
import { useAuth } from "@/hooks/useAuth";
import { useAgents, useCategories, useCreateTicket } from "@/hooks/useTickets";
import type { TicketPriority } from "@/types/api";

const UNASSIGNED = "unassigned";

export function NewTicketPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const createTicket = useCreateTicket();
  const { data: categories } = useCategories();
  const { data: agents } = useAgents();

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [priority, setPriority] = useState<TicketPriority>("medium");
  const [assigneeId, setAssigneeId] = useState(UNASSIGNED);

  const isStaff = user?.role === "admin" || user?.role === "agent";

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!categoryId) {
      toast.error("Please choose a category");
      return;
    }
    try {
      const ticket = await createTicket.mutateAsync({
        title,
        description,
        category_id: categoryId,
        priority,
        assigned_agent_id:
          isStaff && assigneeId !== UNASSIGNED
            ? assigneeId === "me"
              ? (user?.id ?? null)
              : assigneeId
            : null,
      });
      toast.success(`Ticket ${ticket.ticket_number} created`);
      navigate(`/tickets/${ticket.id}`);
    } catch (err) {
      toast.error(apiError(err));
    }
  };

  return (
    <div className="mx-auto max-w-2xl">
      <Card>
        <CardHeader>
          <CardTitle>New ticket</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="title">Title</Label>
              <Input
                id="title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Short summary of the problem"
                maxLength={200}
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="description">Description</Label>
              <Textarea
                id="description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="What happened? What device/service is affected? Any error messages?"
                rows={6}
                required
              />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label>Category</Label>
                <Select value={categoryId} onValueChange={setCategoryId}>
                  <SelectTrigger>
                    <SelectValue placeholder="Choose category" />
                  </SelectTrigger>
                  <SelectContent>
                    {categories?.items.map((c) => (
                      <SelectItem key={c.id} value={c.id}>
                        {c.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Priority</Label>
                <Select value={priority} onValueChange={(v) => setPriority(v as TicketPriority)}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="low">Low</SelectItem>
                    <SelectItem value="medium">Medium</SelectItem>
                    <SelectItem value="high">High</SelectItem>
                    <SelectItem value="urgent">Urgent</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-xs text-muted-foreground">
                  Not sure? Leave it at Medium — staff will adjust if needed.
                </p>
              </div>
            </div>
            {isStaff && (
              <div className="space-y-2">
                <Label>Assign to (optional)</Label>
                <Select value={assigneeId} onValueChange={setAssigneeId}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value={UNASSIGNED}>Unassigned (goes to queue)</SelectItem>
                    {user?.role === "admin" && (
                      <SelectItem value="me">Me ({user.full_name})</SelectItem>
                    )}
                    {agents?.items
                      .filter((a) => user?.role === "admin" || a.id === user?.id)
                      .map((a) => (
                        <SelectItem key={a.id} value={a.id}>
                          {a.full_name} ({a.open_ticket_count} open)
                        </SelectItem>
                      ))}
                  </SelectContent>
                </Select>
                <p className="text-xs text-muted-foreground">
                  {user?.role === "admin"
                    ? "Assign now or leave in the queue."
                    : "You can only assign tickets to yourself."}
                </p>
              </div>
            )}
            <div className="flex justify-end gap-2">
              <Button type="button" variant="outline" onClick={() => navigate(-1)}>
                Cancel
              </Button>
              <Button type="submit" disabled={createTicket.isPending}>
                {createTicket.isPending ? "Creating…" : "Create ticket"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { categoriesApi, ticketsApi, usersApi } from "@/api/tickets";
import type { TicketFilters, TicketStatus } from "@/types/api";

export const ticketKeys = {
  all: ["tickets"] as const,
  list: (filters: TicketFilters) => ["tickets", "list", filters] as const,
  detail: (id: string) => ["tickets", "detail", id] as const,
  comments: (id: string) => ["tickets", "comments", id] as const,
};

export function useTickets(filters: TicketFilters) {
  return useQuery({
    queryKey: ticketKeys.list(filters),
    queryFn: () => ticketsApi.list(filters),
  });
}

export function useTicket(id: string) {
  return useQuery({
    queryKey: ticketKeys.detail(id),
    queryFn: () => ticketsApi.get(id),
    enabled: Boolean(id),
  });
}

export function useCategories() {
  return useQuery({
    queryKey: ["categories"],
    queryFn: categoriesApi.list,
    staleTime: 10 * 60 * 1000,
  });
}

export function useAgents() {
  return useQuery({
    queryKey: ["agents"],
    queryFn: usersApi.agents,
    staleTime: 60 * 1000,
  });
}

export function useCreateTicket() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ticketsApi.create,
    onSuccess: () => qc.invalidateQueries({ queryKey: ticketKeys.all }),
  });
}

export function useTicketComments(ticketId: string) {
  return useQuery({
    queryKey: ticketKeys.comments(ticketId),
    queryFn: () => ticketsApi.comments(ticketId),
    enabled: Boolean(ticketId),
  });
}

export function useAddComment(ticketId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ body, isInternal }: { body: string; isInternal?: boolean }) =>
      ticketsApi.addComment(ticketId, body, isInternal),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ticketKeys.comments(ticketId) });
      qc.invalidateQueries({ queryKey: ticketKeys.detail(ticketId) });
      qc.invalidateQueries({ queryKey: ticketKeys.all });
    },
  });
}

function useInvalidateTicket() {
  const qc = useQueryClient();
  return (ticket: { id: string }) => {
    qc.invalidateQueries({ queryKey: ticketKeys.detail(ticket.id) });
    qc.invalidateQueries({ queryKey: ticketKeys.all });
  };
}

export function useUpdateStatus(ticketId: string) {
  const invalidate = useInvalidateTicket();
  return useMutation({
    mutationFn: ({ status, note }: { status: TicketStatus; note?: string }) =>
      ticketsApi.updateStatus(ticketId, status, note),
    onSuccess: invalidate,
  });
}

export function useAssign(ticketId: string) {
  const invalidate = useInvalidateTicket();
  return useMutation({
    mutationFn: (agentId: string | null) => ticketsApi.assign(ticketId, agentId),
    onSuccess: invalidate,
  });
}

export function useUpdateTicket(ticketId: string) {
  const invalidate = useInvalidateTicket();
  return useMutation({
    mutationFn: (data: Parameters<typeof ticketsApi.update>[1]) =>
      ticketsApi.update(ticketId, data),
    onSuccess: invalidate,
  });
}

export function useAiSummarize(ticketId: string) {
  return useMutation({
    mutationFn: () => ticketsApi.aiSummarize(ticketId),
  });
}

export function useAiDraftReply(ticketId: string) {
  return useMutation({
    mutationFn: () => ticketsApi.aiDraftReply(ticketId),
  });
}
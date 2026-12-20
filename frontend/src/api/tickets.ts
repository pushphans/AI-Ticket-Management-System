import type {
  AgentBrief,
  Category,
  Comment,
  Paginated,
  Ticket,
  TicketFilters,
  TicketPriority,
  TicketStatus,
} from "@/types/api";
import { client } from "./client";

export const ticketsApi = {
  list: async (filters: TicketFilters): Promise<Paginated<Ticket>> =>
    (await client.get("/tickets", { params: filters })).data,

  get: async (id: string): Promise<Ticket> => (await client.get(`/tickets/${id}`)).data,

  create: async (data: {
    title: string;
    description: string;
    category_id: string;
    priority?: TicketPriority;
    assigned_agent_id?: string | null;
  }): Promise<Ticket> => (await client.post("/tickets", data)).data,

  updateStatus: async (
    id: string,
    status: TicketStatus,
    note?: string,
  ): Promise<Ticket> =>
    (await client.patch(`/tickets/${id}/status`, { status, note })).data,

  assign: async (id: string, agentId: string | null): Promise<Ticket> =>
    (await client.patch(`/tickets/${id}/assignment`, { assigned_agent_id: agentId })).data,

  comments: async (ticketId: string): Promise<{ items: Comment[] }> =>
    (await client.get(`/tickets/${ticketId}/comments`)).data,

  addComment: async (
    ticketId: string,
    body: string,
    isInternal = false,
  ): Promise<Comment> =>
    (await client.post(`/tickets/${ticketId}/comments`, { body, is_internal: isInternal })).data,

  update: async (
    id: string,
    data: {
      title?: string;
      description?: string;
      priority?: TicketPriority;
      category_id?: string;
      clear_ai_suggestions?: boolean;
    },
  ): Promise<Ticket> => (await client.patch(`/tickets/${id}`, data)).data,

  aiSummarize: async (ticketId: string): Promise<{ summary: string }> =>
    (await client.post(`/tickets/${ticketId}/ai/summarize`)).data,

  aiDraftReply: async (ticketId: string): Promise<{ draft: string }> =>
    (await client.post(`/tickets/${ticketId}/ai/draft-reply`)).data,
};

export const categoriesApi = {
  list: async (): Promise<{ items: Category[] }> =>
    (await client.get("/categories")).data,
};

export const usersApi = {
  agents: async (): Promise<{ items: AgentBrief[] }> =>
    (await client.get("/agents")).data,
};
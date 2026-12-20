import { client } from "./client";

export interface NotificationItem {
  id: string;
  type: string;
  title: string;
  body: string;
  ticket_id: string | null;
  is_read: boolean;
  created_at: string;
}

export const notificationsApi = {
  list: async (params?: { is_read?: boolean; page?: number }): Promise<{
    items: NotificationItem[];
    total: number;
  }> => (await client.get("/notifications", { params })).data,

  unreadCount: async (): Promise<{ count: number }> =>
    (await client.get("/notifications/unread-count")).data,

  markRead: async (id: string): Promise<void> => {
    await client.patch(`/notifications/${id}/read`);
  },

  markAllRead: async (): Promise<void> => {
    await client.patch("/notifications/read-all");
  },
};
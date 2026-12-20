import { client } from "./client";

export interface AdminDashboard {
  totals: { all: number; unassigned_active: number };
  by_status: Record<string, number>;
  by_priority: Record<string, number>;
  by_category: { name: string; count: number }[];
  agent_workload: { name: string; count: number }[];
}

export interface AgentDashboard {
  assigned_open: number;
  unassigned_open: number;
  resolved_total: number;
}

export interface CustomerDashboard {
  by_status: Record<string, number>;
  total: number;
}

export const dashboardApi = {
  admin: async (): Promise<AdminDashboard> =>
    (await client.get("/dashboard/admin")).data,
  agent: async (): Promise<AgentDashboard> =>
    (await client.get("/dashboard/agent")).data,
  customer: async (): Promise<CustomerDashboard> =>
    (await client.get("/dashboard/customer")).data,
};
import { useQuery } from "@tanstack/react-query";
import { dashboardApi } from "@/api/dashboard";
import { useAuth } from "@/hooks/useAuth";

export function useDashboard() {
  const { user } = useAuth();

  const admin = useQuery({
    queryKey: ["dashboard", "admin"],
    queryFn: dashboardApi.admin,
    enabled: user?.role === "admin",
  });
  const agent = useQuery({
    queryKey: ["dashboard", "agent"],
    queryFn: dashboardApi.agent,
    enabled: user?.role === "agent" || user?.role === "admin",
  });
  const customer = useQuery({
    queryKey: ["dashboard", "customer"],
    queryFn: dashboardApi.customer,
    enabled: user?.role === "customer",
  });

  return { admin, agent, customer };
}
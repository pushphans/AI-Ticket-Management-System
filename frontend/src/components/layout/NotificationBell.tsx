import { useNavigate } from "react-router-dom";
import { formatDistanceToNow } from "date-fns";
import { Bell, CheckCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  useMarkAllRead,
  useMarkRead,
  useNotifications,
  useUnreadCount,
} from "@/hooks/useNotifications";
import { cn } from "@/lib/utils";

export function NotificationBell() {
  const navigate = useNavigate();
  const { data: unread } = useUnreadCount();
  const { data: notifications } = useNotifications();
  const markRead = useMarkRead();
  const markAllRead = useMarkAllRead();

  const count = unread?.count ?? 0;
  const items = notifications?.items ?? [];

  const onClickItem = (id: string, ticketId: string | null) => {
    if (!notifications?.items.find((n) => n.id === id)?.is_read) {
      markRead.mutate(id);
    }
    if (ticketId) {
      navigate(`/tickets/${ticketId}`);
    }
  };

  return (
    <Popover>
      <PopoverTrigger asChild>
        <Button variant="ghost" size="icon" className="relative">
          <Bell className="size-4" />
          {count > 0 && (
            <span className="absolute -right-0.5 -top-0.5 flex size-4 items-center justify-center rounded-full bg-red-600 text-[10px] font-medium text-white">
              {count > 9 ? "9+" : count}
            </span>
          )}
        </Button>
      </PopoverTrigger>
      <PopoverContent align="end" className="w-80 p-0">
        <div className="flex items-center justify-between border-b px-3 py-2">
          <span className="text-sm font-medium">Notifications</span>
          {count > 0 && (
            <Button
              variant="ghost"
              size="sm"
              className="h-7 gap-1 text-xs"
              onClick={() => markAllRead.mutate()}
            >
              <CheckCheck className="size-3" /> Mark all read
            </Button>
          )}
        </div>
        <div className="max-h-80 overflow-y-auto">
          {items.length === 0 && (
            <p className="px-3 py-6 text-center text-sm text-muted-foreground">
              No notifications yet.
            </p>
          )}
          {items.map((n) => (
            <button
              key={n.id}
              onClick={() => onClickItem(n.id, n.ticket_id)}
              className={cn(
                "block w-full border-b px-3 py-2 text-left text-sm last:border-0 hover:bg-muted/50",
                !n.is_read && "bg-blue-50/50 dark:bg-blue-950/20",
              )}
            >
              <p className={cn("font-medium", !n.is_read && "text-foreground")}>{n.title}</p>
              {n.body && (
                <p className="truncate text-xs text-muted-foreground">{n.body}</p>
              )}
              <p className="mt-0.5 text-xs text-muted-foreground">
                {formatDistanceToNow(new Date(n.created_at), { addSuffix: true })}
              </p>
            </button>
          ))}
        </div>
      </PopoverContent>
    </Popover>
  );
}
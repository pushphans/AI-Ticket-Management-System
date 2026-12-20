import { Badge } from "@/components/ui/badge";
import {
  PRIORITY_LABELS,
  STATUS_LABELS,
  type TicketPriority,
  type TicketStatus,
} from "@/types/api";
import { cn } from "@/lib/utils";

const STATUS_STYLES: Record<TicketStatus, string> = {
  open: "bg-blue-100 text-blue-800 border-transparent hover:bg-blue-100",
  in_progress: "bg-amber-100 text-amber-800 border-transparent hover:bg-amber-100",
  resolved: "bg-emerald-100 text-emerald-800 border-transparent hover:bg-emerald-100",
  closed: "bg-gray-100 text-gray-500 border-transparent hover:bg-gray-100",
};

const PRIORITY_STYLES: Record<TicketPriority, string> = {
  low: "bg-gray-100 text-gray-600 border-transparent hover:bg-gray-100",
  medium: "bg-sky-100 text-sky-800 border-transparent hover:bg-sky-100",
  high: "bg-orange-100 text-orange-800 border-transparent hover:bg-orange-100",
  urgent: "bg-red-100 text-red-800 border-transparent hover:bg-red-100",
};

export function StatusBadge({ status, className }: { status: TicketStatus; className?: string }) {
  return (
    <Badge variant="secondary" className={cn(STATUS_STYLES[status], className)}>
      {STATUS_LABELS[status]}
    </Badge>
  );
}

export function PriorityBadge({
  priority,
  className,
}: {
  priority: TicketPriority;
  className?: string;
}) {
  return (
    <Badge variant="secondary" className={cn(PRIORITY_STYLES[priority], className)}>
      {PRIORITY_LABELS[priority]}
    </Badge>
  );
}
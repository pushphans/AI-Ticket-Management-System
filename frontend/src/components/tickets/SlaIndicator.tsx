import { formatDistanceToNow } from "date-fns";

export function SlaIndicator({
  slaDueAt,
  isOverdue,
}: {
  slaDueAt: string | null;
  isOverdue: boolean;
}) {
  if (!slaDueAt) return <span className="text-muted-foreground">—</span>;
  if (isOverdue) {
    return <span className="text-xs font-medium text-red-600">SLA breached</span>;
  }
  return (
    <span className="text-xs text-muted-foreground">
      {formatDistanceToNow(new Date(slaDueAt), { addSuffix: true })}
    </span>
  );
}
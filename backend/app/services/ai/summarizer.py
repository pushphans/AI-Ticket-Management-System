"""Heuristic ticket summarizer: structured template from ticket + comments."""


def summarize_heuristic(ticket_info: dict, comments: list[dict]) -> str:
    number = ticket_info.get("ticket_number", "")
    title = ticket_info.get("title", "")
    status = str(ticket_info.get("status", "")).replace("_", " ")
    priority = ticket_info.get("priority", "")
    reporter = ticket_info.get("reporter", "unknown")
    assignee = ticket_info.get("assigned_agent")

    parts = [
        f'{number} "{title}" — currently {status}, priority {priority}.',
        f"Reported by {reporter}"
        + (f", assigned to {assignee}." if assignee else ", not yet assigned."),
    ]

    public = [c for c in comments if not c.get("is_internal")]
    if public:
        parts.append(f"{len(public)} comment(s) so far.")
        latest = public[-1]
        snippet = latest["body"][:140] + ("…" if len(latest["body"]) > 140 else "")
        parts.append(f"Latest update from {latest.get('author', 'someone')}: {snippet}")
    else:
        parts.append("No comments yet.")

    return " ".join(parts)

"""Heuristic draft-reply generator: category-aware templates."""

TEMPLATES: dict[str, str] = {
    "Hardware": (
        "Thanks for reporting this. We've reviewed the issue and it looks hardware-related. "
        "Could you confirm the device model and whether any error message appears? "
        "In the meantime, a replacement unit may be arranged if the device is under warranty."
    ),
    "Network & Connectivity": (
        "Thanks for reaching out. This looks like a connectivity issue. "
        "Could you try reconnecting to the network and let us know if the problem persists? "
        "If possible, share when it started and whether other devices are affected."
    ),
    "Access & Permissions": (
        "Thanks for the request. For security, we need to verify your identity before "
        "granting or resetting access. Please confirm your manager's approval, and we "
        "will process it as soon as possible."
    ),
    "Email": (
        "Thanks for reporting the email issue. We've checked the mailbox configuration "
        "on our side. Could you confirm whether webmail works and whether the issue "
        "affects sending, receiving, or both?"
    ),
    "Software": (
        "Thanks for the report. This appears to be an application issue. "
        "Could you share the exact error message and whether it happens for all files "
        "or a specific one? We may need to reinstall or patch the application."
    ),
    "Other": (
        "Thanks for reaching out. We've received your ticket and someone from the "
        "IT team will look into it shortly. If you have additional details or "
        "screenshots, please add them as a comment."
    ),
}


def draft_reply_heuristic(ticket_info: dict, comments: list[dict]) -> str:
    category = ticket_info.get("category", "Other")
    number = ticket_info.get("ticket_number", "")
    title = ticket_info.get("title", "")
    base = TEMPLATES.get(category, TEMPLATES["Other"])
    header = f"Re: {number} — {title}\n\n" if number else ""
    return header + base

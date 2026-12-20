"""Heuristic ticket classifier: keyword scoring for category + priority.

Deterministic and offline — used by default and in all tests.
"""

from app.services.ai.provider import AISuggestion

# keyword -> canonical category name (must match seed categories)
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Hardware": [
        "laptop",
        "desktop",
        "screen",
        "monitor",
        "keyboard",
        "mouse",
        "printer",
        "battery",
        "dock",
        "charger",
        "hardware",
        "webcam",
        "headset",
        "machine",
    ],
    "Network & Connectivity": [
        "vpn",
        "wifi",
        "wi-fi",
        "wireless",
        "internet",
        "network",
        "connectivity",
        "ethernet",
        "lan",
        "hotspot",
    ],
    "Access & Permissions": [
        "password",
        "access",
        "permission",
        "account",
        "login",
        "locked out",
        "reset",
        "authentication",
        "2fa",
        "mfa",
    ],
    "Email": [
        "email",
        "outlook",
        "mailbox",
        "smtp",
        "inbox",
        "distribution list",
        "attachment",
        "spam",
    ],
    "Software": [
        "excel",
        "word",
        "office",
        "install",
        "crash",
        "crashes",
        "application",
        "app",
        "teams",
        "jira",
        "software",
        "update",
        "license",
        "blue screen",
    ],
}

URGENT_KEYWORDS = [
    "urgent",
    "asap",
    "critical",
    "blocked",
    "production",
    "down",
    "cannot work",
    "can't work",
    "emergency",
    "outage",
]
HIGH_KEYWORDS = [
    "error",
    "crash",
    "fails",
    "failed",
    "failing",
    "broken",
    "cannot",
    "can't",
    "not working",
]
LOW_KEYWORDS = [
    "request",
    "please arrange",
    "question",
    "minor",
    "cosmetic",
    "nice to have",
    "suggestion",
]


def _match_category(text: str) -> tuple[str, int]:
    best, best_score = "Other", 0
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > best_score:
            best, best_score = category, score
    return best, best_score


def _match_priority(text: str) -> str:
    if any(kw in text for kw in URGENT_KEYWORDS):
        return "urgent"
    if any(kw in text for kw in HIGH_KEYWORDS):
        return "high"
    if any(kw in text for kw in LOW_KEYWORDS):
        return "low"
    return "medium"


def classify_heuristic(title: str, description: str, categories: list[str]) -> AISuggestion:
    """Score title+description against keyword maps.

    `categories` (canonical names from DB) filters results: a matched category
    that does not exist in the system degrades to "Other".
    """
    text = f"{title} {description}".lower()
    category, score = _match_category(text)

    if score == 0:
        category = "Other"
        confidence = 0.3
    else:
        # normalize casing against provided category names when possible
        canonical = {c.lower(): c for c in categories}
        category = canonical.get(category.lower(), category)
        confidence = min(0.5 + score * 0.15, 0.95)

    priority = _match_priority(text)
    return AISuggestion(
        category=category,
        priority=priority,
        confidence=confidence,
        reasoning=f"keyword match (score={score})",
    )

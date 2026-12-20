"""Domain exceptions. Routers stay HTTP-free; main.py maps these to status codes."""


class DomainError(Exception):
    status_code = 400
    code = "domain_error"

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class NotFound(DomainError):
    status_code = 404
    code = "not_found"


class NotAllowed(DomainError):
    status_code = 403
    code = "not_allowed"


class Conflict(DomainError):
    status_code = 409
    code = "conflict"


class InvalidStateTransition(DomainError):
    status_code = 409
    code = "invalid_state_transition"


class UserDisabled(DomainError):
    status_code = 403
    code = "user_disabled"


class InvalidCredentials(DomainError):
    status_code = 401
    code = "invalid_credentials"


class Unauthorized(DomainError):
    """Missing / invalid / expired token."""

    status_code = 401
    code = "unauthorized"


class RateLimited(DomainError):
    """Too many requests (throttled endpoint)."""

    status_code = 429
    code = "rate_limited"

    def __init__(self, detail: str, retry_after: int = 60) -> None:
        super().__init__(detail)
        self.retry_after = retry_after

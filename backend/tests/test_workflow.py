"""Ticket workflow state machine tests (docs/02 §5).

Valid transitions:
  OPEN -> IN_PROGRESS (agent assigned / admin), OPEN -> RESOLVED (agent/admin)
  IN_PROGRESS -> RESOLVED, IN_PROGRESS -> OPEN
  RESOLVED -> CLOSED (agent/admin/customer-owner)
  CLOSED -> OPEN (customer-owner/admin), RESOLVED -> IN_PROGRESS (customer reopen)
All other transitions rejected with 409.
"""

import pytest

from app.models import TicketPriority, TicketStatus
from app.models.ticket import SLA_HOURS
from app.services.ticket import validate_transition

pytestmark = pytest.mark.anyio


def test_sla_hours_map():
    assert SLA_HOURS[TicketPriority.URGENT] == 4
    assert SLA_HOURS[TicketPriority.HIGH] == 8
    assert SLA_HOURS[TicketPriority.MEDIUM] == 24
    assert SLA_HOURS[TicketPriority.LOW] == 72


VALID_TRANSITIONS = [
    (TicketStatus.OPEN, TicketStatus.IN_PROGRESS),
    (TicketStatus.OPEN, TicketStatus.RESOLVED),
    (TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED),
    (TicketStatus.IN_PROGRESS, TicketStatus.OPEN),
    (TicketStatus.RESOLVED, TicketStatus.CLOSED),
    (TicketStatus.CLOSED, TicketStatus.OPEN),
    (TicketStatus.RESOLVED, TicketStatus.IN_PROGRESS),
]

INVALID_TRANSITIONS = [
    (TicketStatus.OPEN, TicketStatus.CLOSED),
    (TicketStatus.CLOSED, TicketStatus.RESOLVED),
    (TicketStatus.CLOSED, TicketStatus.IN_PROGRESS),
    (TicketStatus.IN_PROGRESS, TicketStatus.CLOSED),
    (TicketStatus.OPEN, TicketStatus.OPEN),
    (TicketStatus.RESOLVED, TicketStatus.RESOLVED),
    (TicketStatus.CLOSED, TicketStatus.CLOSED),
]


@pytest.mark.parametrize("from_s,to_s", VALID_TRANSITIONS)
def test_valid_transitions_accepted(from_s, to_s):
    validate_transition(from_s, to_s)  # must not raise


@pytest.mark.parametrize("from_s,to_s", INVALID_TRANSITIONS)
def test_invalid_transitions_rejected(from_s, to_s):
    from app.core.exceptions import InvalidStateTransition

    with pytest.raises(InvalidStateTransition):
        validate_transition(from_s, to_s)

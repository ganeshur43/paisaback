from __future__ import annotations

from paisaback.domain.models import FailureClass

RULE_MAP: dict[str, FailureClass] = {
    "insufficient_funds": FailureClass.INSUFFICIENT_FUNDS,
    "bank_down": FailureClass.BANK_DOWNTIME,
    "upi_timeout": FailureClass.UPI_TIMEOUT_PENDING,
}


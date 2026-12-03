from __future__ import annotations

from paisaback.domain.models import FailureClass


def normalize_event(event: dict) -> dict:
    return {"event_type": event.get("event"), "payload": event.get("payload", {})}


def map_error_to_class(error_code: str | None) -> FailureClass:
    if error_code == "BAD_REQUEST_ERROR":
        return FailureClass.NETWORK_ERROR
    return FailureClass.UPI_TIMEOUT_PENDING


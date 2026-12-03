from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class AuditEvent:
    id: str
    failure_id: str
    stage: str
    actor: str
    detail: dict[str, str]
    at: datetime = field(default_factory=lambda: datetime.now(UTC))


class AuditLog:
    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def append(self, event: AuditEvent) -> None:
        self._events.append(event)

    def by_failure(self, failure_id: str) -> list[AuditEvent]:
        return [event for event in self._events if event.failure_id == failure_id]

    def explain(self, failure_id: str) -> list[dict[str, str]]:
        return [
            {"stage": e.stage, "actor": e.actor, "detail": str(e.detail), "at": e.at.isoformat()}
            for e in self.by_failure(failure_id)
        ]


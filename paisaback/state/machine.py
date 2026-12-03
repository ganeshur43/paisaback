from __future__ import annotations

from paisaback.domain.models import FailureState


class InvalidTransitionError(ValueError):
    pass


class StateMachine:
    allowed: dict[FailureState, set[FailureState]] = {
        FailureState.DETECTED: {FailureState.DIAGNOSED},
        FailureState.DIAGNOSED: {FailureState.DECIDED},
        FailureState.DECIDED: {FailureState.ACTION_TAKEN, FailureState.ABANDONED},
        FailureState.ACTION_TAKEN: {
            FailureState.RECOVERED,
            FailureState.RETRY_SCHEDULED,
            FailureState.AWAITING_CUSTOMER,
            FailureState.ESCALATED,
            FailureState.ABANDONED,
        },
        FailureState.RECOVERED: set(),
        FailureState.RETRY_SCHEDULED: {FailureState.ACTION_TAKEN, FailureState.RECOVERED},
        FailureState.AWAITING_CUSTOMER: {
            FailureState.ACTION_TAKEN,
            FailureState.RECOVERED,
            FailureState.ABANDONED,
        },
        FailureState.ESCALATED: {FailureState.RECOVERED, FailureState.ABANDONED},
        FailureState.ABANDONED: set(),
    }

    @classmethod
    def transition(cls, current: FailureState, nxt: FailureState) -> FailureState:
        if nxt not in cls.allowed[current]:
            raise InvalidTransitionError(f"Illegal transition {current} -> {nxt}")
        return nxt


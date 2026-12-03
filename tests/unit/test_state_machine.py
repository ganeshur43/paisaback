import pytest

from paisaback.domain.models import FailureState
from paisaback.state.machine import InvalidTransitionError, StateMachine


def test_valid_transition_path() -> None:
    current = FailureState.DETECTED
    current = StateMachine.transition(current, FailureState.DIAGNOSED)
    current = StateMachine.transition(current, FailureState.DECIDED)
    current = StateMachine.transition(current, FailureState.ACTION_TAKEN)
    current = StateMachine.transition(current, FailureState.RECOVERED)
    assert current == FailureState.RECOVERED


def test_invalid_transition_raises() -> None:
    with pytest.raises(InvalidTransitionError):
        StateMachine.transition(FailureState.DETECTED, FailureState.RECOVERED)


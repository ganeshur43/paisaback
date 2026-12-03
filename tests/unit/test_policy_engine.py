from datetime import UTC, datetime

from paisaback.domain.models import Customer, Failure, FailureClass, FailureMethod, FailureSource
from paisaback.policy.engine import DecisionContext, decide


def _failure(amount_paise: int = 10000) -> Failure:
    return Failure(
        id="f1",
        merchant_id="m1",
        customer_id="c1",
        source=FailureSource.PAYMENT,
        amount_paise=amount_paise,
        method=FailureMethod.UPI,
        first_failed_at=datetime.now(UTC),
    )


def test_dispute_stops_all() -> None:
    decision = decide(
        failure=_failure(),
        customer=Customer(id="c1", dispute_open=True),
        history_attempts=0,
        context=DecisionContext(
            failure_class=FailureClass.INSUFFICIENT_FUNDS,
            recovery_probability=0.5,
            contact_cost_paise=100,
            expected_recovery_multiplier=1.0,
            now=datetime.now(UTC),
            max_attempts=3,
        ),
    )
    assert decision.intervention.value == "ABANDON"


def test_payday_retry_for_insufficient_funds() -> None:
    decision = decide(
        failure=_failure(),
        customer=Customer(id="c1", payday_day=7),
        history_attempts=0,
        context=DecisionContext(
            failure_class=FailureClass.INSUFFICIENT_FUNDS,
            recovery_probability=0.5,
            contact_cost_paise=100,
            expected_recovery_multiplier=1.0,
            now=datetime(2026, 1, 2, tzinfo=UTC),
            max_attempts=3,
        ),
    )
    assert decision.intervention.value == "RETRY_AT_PAYDAY"
    assert decision.schedule_at is not None


def test_hard_decline_switches_method() -> None:
    decision = decide(
        failure=_failure(),
        customer=Customer(id="c1"),
        history_attempts=0,
        context=DecisionContext(
            failure_class=FailureClass.CARD_EXPIRED,
            recovery_probability=0.5,
            contact_cost_paise=100,
            expected_recovery_multiplier=1.0,
            now=datetime.now(UTC),
            max_attempts=3,
        ),
    )
    assert decision.intervention.value == "SWITCH_METHOD_LINK"


def test_retry_cap_abandons() -> None:
    decision = decide(
        failure=_failure(),
        customer=Customer(id="c1"),
        history_attempts=3,
        context=DecisionContext(
            failure_class=FailureClass.BANK_DOWNTIME,
            recovery_probability=0.5,
            contact_cost_paise=100,
            expected_recovery_multiplier=1.0,
            now=datetime.now(UTC),
            max_attempts=3,
        ),
    )
    assert decision.intervention.value == "ABANDON"


def test_low_expected_value_abandons() -> None:
    decision = decide(
        failure=_failure(amount_paise=100),
        customer=Customer(id="c1"),
        history_attempts=0,
        context=DecisionContext(
            failure_class=FailureClass.BANK_DOWNTIME,
            recovery_probability=0.1,
            contact_cost_paise=200,
            expected_recovery_multiplier=1.0,
            now=datetime.now(UTC),
            max_attempts=3,
        ),
    )
    assert decision.intervention.value == "ABANDON"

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


def test_policy_link_reminder_and_abandon_ladder() -> None:
    now = datetime.now(UTC)
    ctx = DecisionContext(
        failure_class=FailureClass.BANK_DOWNTIME,
        recovery_probability=0.8,
        contact_cost_paise=100,
        expected_recovery_multiplier=1.0,
        now=now,
        max_attempts=3,
    )
    cfg = {"classes": {"bank_downtime": {"ladder": ["SEND_PAYMENT_LINK", "SEND_REMINDER", "ABANDON"]}}}
    link = decide(_failure(), Customer(id="c1"), 0, ctx, cfg)
    reminder = decide(_failure(), Customer(id="c1"), 1, ctx, cfg)
    abandon = decide(_failure(), Customer(id="c1"), 2, ctx, cfg)
    assert link.intervention.value == "SEND_PAYMENT_LINK"
    assert reminder.intervention.value == "SEND_REMINDER"
    assert abandon.intervention.value == "ABANDON"


def test_hard_decline_escalates_after_switch() -> None:
    first = decide(
        _failure(),
        Customer(id="c1"),
        0,
        DecisionContext(FailureClass.CARD_EXPIRED, 0.5, 100, 1.0, datetime.now(UTC), 3),
    )
    later = decide(
        _failure(),
        Customer(id="c1"),
        1,
        DecisionContext(FailureClass.CARD_EXPIRED, 0.5, 100, 1.0, datetime.now(UTC), 3),
    )
    assert first.intervention.value == "SWITCH_METHOD_LINK"
    assert later.intervention.value == "ESCALATE_HUMAN"


def test_intent_loss_stays_on_link_or_reminder() -> None:
    ctx = DecisionContext(FailureClass.CHECKOUT_ABANDONED, 0.5, 100, 1.0, datetime.now(UTC), 3)
    link = decide(_failure(), Customer(id="c1"), 0, ctx)
    reminder = decide(_failure(), Customer(id="c1"), 1, ctx)
    assert link.intervention.value == "SEND_PAYMENT_LINK"
    assert reminder.intervention.value == "SEND_REMINDER"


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

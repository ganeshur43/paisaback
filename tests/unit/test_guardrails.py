from datetime import UTC, datetime

import yaml

from paisaback.domain.models import (
    ActionType,
    Customer,
    Failure,
    FailureClass,
    FailureMethod,
    FailureSource,
)
from paisaback.guardrails.checker import (
    ActionProposal,
    Allow,
    Block,
    GuardrailChecker,
    NeedsApproval,
)


def _cfg() -> dict:
    with open("config/compliance.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _failure(amount: int = 10000) -> Failure:
    return Failure(
        id="f1",
        merchant_id="m1",
        customer_id="c1",
        source=FailureSource.PAYMENT,
        amount_paise=amount,
        method=FailureMethod.UPI,
        first_failed_at=datetime.now(UTC),
    )


def test_block_on_opt_out() -> None:
    checker = GuardrailChecker(_cfg())
    result = checker.check(
        failure=_failure(),
        customer=Customer(id="c1", opted_out=True),
        proposal=ActionProposal(
            action_type=ActionType.SEND_REMINDER,
            failure_class=FailureClass.INSUFFICIENT_FUNDS,
            attempt_no=1,
            schedule_at=datetime(2026, 1, 5, 6, tzinfo=UTC),
            idempotency_key="k1",
            message_text="Hi from merchant, please pay. Reply STOP to opt out.",
        ),
        contacts_last_7d=0,
    )
    assert isinstance(result, Block)


def test_high_amount_needs_approval() -> None:
    checker = GuardrailChecker(_cfg())
    result = checker.check(
        failure=_failure(amount=2500000),
        customer=Customer(id="c1"),
        proposal=ActionProposal(
            action_type=ActionType.SEND_PAYMENT_LINK,
            failure_class=FailureClass.INSUFFICIENT_FUNDS,
            attempt_no=1,
            schedule_at=datetime(2026, 1, 5, 10, tzinfo=UTC),
            idempotency_key="k2",
            message_text="Hi from merchant, please pay. Reply STOP to opt out.",
        ),
        contacts_last_7d=0,
    )
    assert isinstance(result, NeedsApproval)


def test_duplicate_idempotency_blocked() -> None:
    checker = GuardrailChecker(_cfg())
    proposal = ActionProposal(
        action_type=ActionType.SEND_REMINDER,
        failure_class=FailureClass.INSUFFICIENT_FUNDS,
        attempt_no=1,
        schedule_at=datetime(2026, 1, 5, 10, tzinfo=UTC),
        idempotency_key="dup-key",
        message_text="Hi from merchant paisaback, please pay. Reply STOP to opt out.",
    )
    first = checker.check(_failure(), Customer(id="c1"), proposal, contacts_last_7d=0)
    second = checker.check(_failure(), Customer(id="c1"), proposal, contacts_last_7d=0)
    assert isinstance(first, Allow)
    assert isinstance(second, Block)


def test_message_safety_blocks_forbidden_phrase() -> None:
    checker = GuardrailChecker(_cfg())
    result = checker.check(
        failure=_failure(),
        customer=Customer(id="c1"),
        proposal=ActionProposal(
            action_type=ActionType.SEND_REMINDER,
            failure_class=FailureClass.INSUFFICIENT_FUNDS,
            attempt_no=1,
            schedule_at=datetime(2026, 1, 5, 10, tzinfo=UTC),
            idempotency_key="k-safe",
            message_text="Final warning from merchant. Pay now. Reply STOP to opt out.",
        ),
        contacts_last_7d=0,
    )
    assert isinstance(result, Block)


def test_predebit_requires_min_lead_time() -> None:
    checker = GuardrailChecker(_cfg())
    schedule_at = datetime(2026, 1, 5, 10, tzinfo=UTC)
    result = checker.check(
        failure=_failure(),
        customer=Customer(id="c1"),
        proposal=ActionProposal(
            action_type=ActionType.SEND_PREDEBIT_NOTICE,
            failure_class=FailureClass.INSUFFICIENT_FUNDS,
            attempt_no=1,
            schedule_at=schedule_at,
            predebit_notice_sent_at=schedule_at,
            idempotency_key="k-predebit",
            message_text="Hi from merchant paisaback. Reply STOP to opt out.",
        ),
        contacts_last_7d=0,
    )
    assert isinstance(result, Block)


def test_hard_decline_blocks_retry_same() -> None:
    checker = GuardrailChecker(_cfg())
    result = checker.check(
        failure=_failure(),
        customer=Customer(id="c1"),
        proposal=ActionProposal(
            action_type=ActionType.RETRY_SAME,
            failure_class=FailureClass.CARD_EXPIRED,
            attempt_no=1,
            schedule_at=datetime(2026, 1, 5, 10, tzinfo=timezone.utc),
            idempotency_key="k-hard",
            message_text="Hi from merchant paisaback. Reply STOP to opt out.",
        ),
        contacts_last_7d=0,
    )
    assert isinstance(result, Block)

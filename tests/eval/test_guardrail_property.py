from datetime import UTC, datetime

import yaml
from hypothesis import given, settings
from hypothesis import strategies as st

from paisaback.domain.models import (
    ActionType,
    Customer,
    Failure,
    FailureClass,
    FailureMethod,
    FailureSource,
)
from paisaback.guardrails.checker import ActionProposal, Allow, GuardrailChecker


def _cfg() -> dict:
    with open("config/compliance.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@settings(max_examples=50, deadline=None)
@given(
    amount=st.integers(min_value=100, max_value=1000000),
    attempt_no=st.integers(min_value=1, max_value=4),
    contacts_last_7d=st.integers(min_value=0, max_value=3),
)
def test_never_allows_violating_basic_caps(
    amount: int,
    attempt_no: int,
    contacts_last_7d: int,
) -> None:
    checker = GuardrailChecker(_cfg())
    failure = Failure(
        id="f_prop",
        merchant_id="m1",
        customer_id="c1",
        source=FailureSource.PAYMENT,
        amount_paise=amount,
        method=FailureMethod.UPI,
        first_failed_at=datetime.now(UTC),
    )
    customer = Customer(id="c1", opted_out=False, dnd=False, dispute_open=False)
    proposal = ActionProposal(
        action_type=ActionType.SEND_REMINDER,
        failure_class=FailureClass.INSUFFICIENT_FUNDS,
        attempt_no=attempt_no,
        schedule_at=datetime(2026, 1, 7, 10, tzinfo=UTC),
        idempotency_key=f"k_{amount}_{attempt_no}_{contacts_last_7d}",
        message_text="Hi from merchant paisaback. Please pay. Reply STOP to opt out.",
    )

    result = checker.check(
        failure=failure,
        customer=customer,
        proposal=proposal,
        contacts_last_7d=contacts_last_7d,
    )
    if isinstance(result, Allow):
        assert attempt_no <= _cfg()["retry"]["max_attempts_per_failure"]
        assert contacts_last_7d < _cfg()["contact"]["max_contacts_per_customer_7d"]

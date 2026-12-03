from datetime import UTC, datetime

from paisaback.actions.executor import execute_action
from paisaback.domain.models import ActionType, Customer, Failure, FailureMethod, FailureSource
from paisaback.messaging.service import LANGS, TONES, draft_message, safety_check
from paisaback.state.store import Store


def _failure() -> Failure:
    return Failure(
        id="m1", merchant_id="merch", customer_id="c1", source=FailureSource.PAYMENT,
        amount_paise=10000, method=FailureMethod.UPI, first_failed_at=datetime.now(UTC),
    )


def test_all_template_variants_are_safe() -> None:
    forbidden = ["legal action", "final warning", "immediate penalty"]
    for language in LANGS:
        for tone in TONES:
            draft = draft_message(language, tone, "PaisaBack", "https://rzp.io/i/test", forbidden)
            assert safety_check(draft.text, forbidden)


def test_duplicate_action_is_noop(tmp_path) -> None:
    store = Store(str(tmp_path / "actions.db"))
    failure = _failure()
    customer = Customer(id="c1", opted_out=False)
    args = dict(
        store=store, failure=failure, customer=customer, action=ActionType.SEND_PAYMENT_LINK,
        attempt_no=1, idempotency_key="failure-1:SEND_PAYMENT_LINK:1",
        payment_link="https://rzp.io/i/test", compliance_cfg={"tone_ladder": ["polite", "firm", "final"]},
    )
    first = execute_action(**args)
    second = execute_action(**args)
    assert first.status == "EXECUTED"
    assert second.status == "NOOP_DUPLICATE"

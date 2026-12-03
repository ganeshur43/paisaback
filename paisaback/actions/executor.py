from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from paisaback.domain.models import ActionType, Customer, Failure
from paisaback.messaging.service import draft_message
from paisaback.state.store import Store


@dataclass(frozen=True)
class ActionResult:
    status: str
    detail: dict


def execute_action(
    store: Store,
    failure: Failure,
    customer: Customer,
    action: ActionType,
    attempt_no: int,
    idempotency_key: str,
    payment_link: str,
    compliance_cfg: dict,
) -> ActionResult:
    inserted = store.mark_action(idempotency_key, failure.id, action.value, attempt_no, "STARTED")
    if not inserted:
        return ActionResult(status="NOOP_DUPLICATE", detail={"idempotency_key": idempotency_key})

    if action in {
        ActionType.SEND_REMINDER,
        ActionType.SEND_PAYMENT_LINK,
        ActionType.SWITCH_METHOD_LINK,
    }:
        tone_idx = min(attempt_no, len(compliance_cfg.get("tone_ladder", ["polite"])) - 1)
        tone = compliance_cfg.get("tone_ladder", ["polite"])[tone_idx]
        drafted = draft_message(
            language=customer.language_pref,
            tone=tone,
            merchant="Merchant",
            link=payment_link,
            forbidden_phrases=compliance_cfg.get("messaging", {}).get("forbidden_phrases", []),
        )
        outbox_id = f"out_{failure.id}_{action.value}_{attempt_no}"
        store.add_outbox(outbox_id, failure.id, "sms", drafted.text, status="DELIVERED")
        return ActionResult(
            status="EXECUTED", detail={"outbox_id": outbox_id, "message": drafted.text}
        )

    if action in {ActionType.RETRY_SAME, ActionType.RETRY_AT_PAYDAY}:
        return ActionResult(status="EXECUTED", detail={"retry_attempt": attempt_no})

    if action == ActionType.ESCALATE_HUMAN:
        approval_id = f"appr_{failure.id}_{attempt_no}"
        store.add_approval(approval_id, failure.id, action.value, "Escalated by policy")
        return ActionResult(status="EXECUTED", detail={"approval_id": approval_id})

    if action == ActionType.ABANDON:
        return ActionResult(
            status="EXECUTED", detail={"abandoned_at": datetime.now(UTC).isoformat()}
        )

    return ActionResult(status="EXECUTED", detail={"action": action.value})

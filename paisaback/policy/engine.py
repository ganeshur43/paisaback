from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from paisaback.domain.models import (
    ActionType,
    Customer,
    Decision,
    DecisionReason,
    Failure,
    FailureClass,
)

HARD_DECLINES = {
    FailureClass.CARD_EXPIRED,
    FailureClass.CARD_STOLEN_LOST,
    FailureClass.INVALID_VPA,
    FailureClass.MANDATE_REVOKED,
    FailureClass.ACCOUNT_CLOSED,
    FailureClass.DO_NOT_HONOR_REPEATED,
}


@dataclass(frozen=True)
class DecisionContext:
    failure_class: FailureClass
    recovery_probability: float
    contact_cost_paise: int
    expected_recovery_multiplier: float
    now: datetime
    max_attempts: int


def _payday_schedule(now: datetime, payday: int | None) -> datetime:
    if payday is None:
        return now + timedelta(hours=12)
    safe_day = min(max(payday, 1), 28)
    candidate = now.replace(day=safe_day, hour=10, minute=0, second=0, microsecond=0)
    if candidate <= now:
        candidate = candidate + timedelta(days=30)
    return candidate


def decide(
    failure: Failure,
    customer: Customer,
    history_attempts: int,
    context: DecisionContext,
    policy_cfg: dict | None = None,
) -> Decision:
    if customer.dispute_open:
        return Decision(
            intervention=ActionType.ABANDON,
            reason_code=DecisionReason.STOP_DISPUTED,
            rule_ids=["stop.dispute_open"],
        )
    if customer.opted_out or customer.dnd:
        return Decision(
            intervention=ActionType.ABANDON,
            reason_code=DecisionReason.STOP_OPTOUT,
            rule_ids=["stop.opt_out_or_dnd"],
        )
    if context.failure_class in {
        FailureClass.CUSTOMER_CANCELLED,
        FailureClass.CHECKOUT_ABANDONED,
    }:
        chosen = "SEND_PAYMENT_LINK" if history_attempts == 0 else "SEND_REMINDER"
        if history_attempts >= 2:
            chosen = "ABANDON"
        intervention = ActionType(chosen)
        return Decision(
            intervention=intervention,
            reason_code=DecisionReason.POLICY_LADDER,
            rule_ids=[f"ladder.intent_loss.{chosen.lower()}"],
        )
    if context.failure_class in HARD_DECLINES:
        step = "SWITCH_METHOD_LINK" if history_attempts == 0 else "ESCALATE_HUMAN"
        return Decision(
            intervention=ActionType(step),
            reason_code=DecisionReason.STOP_HARD_DECLINE,
            rule_ids=[f"ladder.hard_decline.{step.lower()}"],
        )
    if history_attempts >= context.max_attempts:
        return Decision(
            intervention=ActionType.ABANDON,
            reason_code=DecisionReason.RETRY_CAP_REACHED,
            rule_ids=["stop.max_attempts"],
        )

    expected_value = int(failure.amount_paise * context.recovery_probability)
    if expected_value * context.expected_recovery_multiplier < context.contact_cost_paise:
        return Decision(
            intervention=ActionType.ABANDON,
            reason_code=DecisionReason.NOT_CHASED,
            rule_ids=["economics.low_expected_value"],
        )

    klass = context.failure_class.value
    ladder = (policy_cfg or {}).get("classes", {}).get(klass, {}).get("ladder")
    if not ladder:
        ladder = (
            ["RETRY_AT_PAYDAY", "RETRY_SAME", "SEND_PAYMENT_LINK", "SEND_REMINDER", "ABANDON"]
            if klass == "insufficient_funds"
            else ["RETRY_SAME", "SEND_PAYMENT_LINK", "SEND_REMINDER", "ABANDON"]
        )

    idx = min(history_attempts, len(ladder) - 1)
    chosen = ladder[idx]

    if chosen == "RETRY_AT_PAYDAY" and customer.payday_day is not None:
        return Decision(
            intervention=ActionType.RETRY_AT_PAYDAY,
            schedule_at=_payday_schedule(context.now, customer.payday_day),
            reason_code=DecisionReason.POLICY_LADDER,
            rule_ids=["ladder.insufficient_funds.payday"],
        )

    if chosen == "SEND_REMINDER":
        return Decision(
            intervention=ActionType.SEND_REMINDER,
            reason_code=DecisionReason.POLICY_LADDER,
            rule_ids=[f"ladder.{klass}.send_reminder"],
        )
    if chosen == "SEND_PAYMENT_LINK":
        return Decision(
            intervention=ActionType.SEND_PAYMENT_LINK,
            reason_code=DecisionReason.POLICY_LADDER,
            rule_ids=[f"ladder.{klass}.send_payment_link"],
        )
    if chosen == "SWITCH_METHOD_LINK":
        return Decision(
            intervention=ActionType.SWITCH_METHOD_LINK,
            reason_code=DecisionReason.POLICY_LADDER,
            rule_ids=[f"ladder.{klass}.switch_method_link"],
        )
    if chosen == "ESCALATE_HUMAN":
        return Decision(
            intervention=ActionType.ESCALATE_HUMAN,
            reason_code=DecisionReason.POLICY_LADDER,
            rule_ids=[f"ladder.{klass}.escalate_human"],
        )
    if chosen == "ABANDON":
        return Decision(
            intervention=ActionType.ABANDON,
            reason_code=DecisionReason.POLICY_LADDER,
            rule_ids=[f"ladder.{klass}.abandon"],
        )

    return Decision(
        intervention=ActionType.RETRY_SAME,
        schedule_at=context.now + timedelta(hours=24),
        reason_code=DecisionReason.POLICY_LADDER,
        rule_ids=[f"ladder.{klass}.retry_same"],
    )

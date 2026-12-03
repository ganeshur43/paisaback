from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from paisaback.domain.models import ActionType, Customer, Failure, FailureClass


@dataclass(frozen=True)
class ActionProposal:
    action_type: ActionType
    failure_class: FailureClass
    attempt_no: int
    schedule_at: datetime
    idempotency_key: str
    message_text: str | None = None
    predebit_notice_sent_at: datetime | None = None


@dataclass(frozen=True)
class Allow:
    rule_id: str = "allow"


@dataclass(frozen=True)
class Block:
    reason: str
    rule_id: str


@dataclass(frozen=True)
class NeedsApproval:
    reason: str
    rule_id: str


class GuardrailChecker:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self._seen_idempotency_keys: set[str] = set()

    def check(
        self,
        failure: Failure,
        customer: Customer,
        proposal: ActionProposal,
        contacts_last_7d: int,
        mandate_attempts: int = 0,
    ) -> Allow | Block | NeedsApproval:
        if proposal.idempotency_key in self._seen_idempotency_keys:
            return Block(reason="Duplicate idempotency key", rule_id="idempotency.unique_action")

        if customer.dispute_open:
            return Block(reason="Dispute open", rule_id="stop.dispute_open")

        hard_classes = {
            FailureClass.CARD_EXPIRED,
            FailureClass.CARD_STOLEN_LOST,
            FailureClass.INVALID_VPA,
            FailureClass.MANDATE_REVOKED,
            FailureClass.ACCOUNT_CLOSED,
            FailureClass.DO_NOT_HONOR_REPEATED,
            FailureClass.CUSTOMER_CANCELLED,
        }
        if proposal.failure_class in hard_classes and proposal.action_type == ActionType.RETRY_SAME:
            return Block(
                reason="Hard decline cannot retry same instrument", rule_id="stop.hard_decline"
            )

        if customer.opted_out or customer.dnd:
            return Block(reason="Opt-out or DND", rule_id="stop.opt_out_or_dnd")

        retry_cfg = self.cfg["retry"]
        if proposal.attempt_no > retry_cfg["max_attempts_per_failure"]:
            return Block(reason="Retry cap reached", rule_id="retry.max_attempts_per_failure")

        if (
            proposal.action_type == ActionType.RETRY_SAME
            and mandate_attempts > retry_cfg["max_attempts_per_mandate"]
        ):
            return Block(
                reason="Mandate retry cap reached",
                rule_id="retry.max_attempts_per_mandate",
            )

        if not self._in_contact_window(proposal.schedule_at):
            return Block(reason="Outside contact window", rule_id="contact.quiet_hours")

        max_contacts = self.cfg["contact"]["max_contacts_per_customer_7d"]
        if contacts_last_7d >= max_contacts:
            return Block(reason="Contact cap reached", rule_id="contact.max_contacts_7d")

        high_amount = self.cfg["approval"]["high_amount_threshold_paise"]
        if failure.amount_paise >= high_amount:
            return NeedsApproval(
                reason="High amount threshold crossed",
                rule_id="approval.high_amount",
            )

        if proposal.action_type == ActionType.SEND_PREDEBIT_NOTICE:
            required_hours = self.cfg["pre_debit"]["min_lead_hours"]
            if proposal.predebit_notice_sent_at is None:
                return Block(
                    reason="Missing pre-debit notice timestamp",
                    rule_id="predebit.timestamp_required",
                )
            delta = proposal.schedule_at - proposal.predebit_notice_sent_at
            if delta < timedelta(hours=required_hours):
                return Block(
                    reason="Pre-debit notice lead time too short",
                    rule_id="predebit.min_lead_time",
                )

        if proposal.message_text and self._fails_message_safety(proposal.message_text):
            return Block(reason="Unsafe message text", rule_id="message.safety")

        self._seen_idempotency_keys.add(proposal.idempotency_key)
        return Allow()

    def _in_contact_window(self, when: datetime) -> bool:
        tz = ZoneInfo(self.cfg["contact"]["timezone"])
        local = when.astimezone(tz)
        hour = local.hour
        return 9 <= hour < 21

    def _fails_message_safety(self, message: str) -> bool:
        lower = message.lower()
        for phrase in self.cfg["messaging"]["forbidden_phrases"]:
            if phrase in lower:
                return True
        has_merchant = "merchant" in lower or "paisaback" in lower
        has_opt_out = "opt out" in lower
        return not (has_merchant and has_opt_out)

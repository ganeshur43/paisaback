from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class FailureSource(str, Enum):
    PAYMENT = "payment"
    SUBSCRIPTION = "subscription"
    INVOICE = "invoice"
    CHECKOUT = "checkout"


class FailureMethod(str, Enum):
    CARD = "card"
    UPI = "upi"
    NETBANKING = "netbanking"
    WALLET = "wallet"
    UPI_AUTOPAY = "upi_autopay"
    EMANDATE = "emandate"


class FailureState(str, Enum):
    DETECTED = "DETECTED"
    DIAGNOSED = "DIAGNOSED"
    DECIDED = "DECIDED"
    ACTION_TAKEN = "ACTION_TAKEN"
    RECOVERED = "RECOVERED"
    RETRY_SCHEDULED = "RETRY_SCHEDULED"
    AWAITING_CUSTOMER = "AWAITING_CUSTOMER"
    ESCALATED = "ESCALATED"
    ABANDONED = "ABANDONED"


class FailureClass(str, Enum):
    INSUFFICIENT_FUNDS = "insufficient_funds"
    BANK_DOWNTIME = "bank_downtime"
    UPI_TIMEOUT_PENDING = "upi_timeout_pending"
    NETWORK_ERROR = "network_error"
    THREE_DS_NOT_COMPLETED = "3ds_not_completed"
    ISSUER_DECLINED_TEMP = "issuer_declined_temporary"
    DAILY_LIMIT_EXCEEDED = "daily_limit_exceeded"
    CARD_EXPIRED = "card_expired"
    CARD_STOLEN_LOST = "card_stolen_or_lost"
    INVALID_VPA = "invalid_vpa"
    MANDATE_REVOKED = "mandate_revoked"
    ACCOUNT_CLOSED = "account_closed"
    DO_NOT_HONOR_REPEATED = "do_not_honor_repeated"
    CUSTOMER_CANCELLED = "customer_cancelled_intent_to_pay"
    CHECKOUT_ABANDONED = "checkout_abandoned"
    DISPUTED = "disputed"


class ActionType(str, Enum):
    RETRY_SAME = "RETRY_SAME"
    RETRY_AT_PAYDAY = "RETRY_AT_PAYDAY"
    SWITCH_METHOD_LINK = "SWITCH_METHOD_LINK"
    SEND_PAYMENT_LINK = "SEND_PAYMENT_LINK"
    SEND_REMINDER = "SEND_REMINDER"
    SEND_PREDEBIT_NOTICE = "SEND_PREDEBIT_NOTICE"
    REQUEST_HUMAN_APPROVAL = "REQUEST_HUMAN_APPROVAL"
    ESCALATE_HUMAN = "ESCALATE_HUMAN"
    ABANDON = "ABANDON"


class Failure(BaseModel):
    id: str
    merchant_id: str
    customer_id: str
    source: FailureSource
    amount_paise: int = Field(ge=0)
    method: FailureMethod
    razorpay_error_code: str | None = None
    error_reason: str | None = None
    error_source: str | None = None
    bank: str | None = None
    attempt_count: int = Field(default=0, ge=0)
    first_failed_at: datetime
    state: FailureState = FailureState.DETECTED
    metadata: dict[str, str] = Field(default_factory=dict)


class Customer(BaseModel):
    id: str
    language_pref: str = "en"
    channel_prefs: list[str] = Field(default_factory=lambda: ["sms"])
    dnd: bool = False
    opted_out: bool = False
    payday_day: int | None = None
    historical_success_rate: float = Field(default=0.5, ge=0.0, le=1.0)
    dispute_open: bool = False


class DecisionReason(str, Enum):
    POLICY_LADDER = "policy_ladder"
    LOW_EXPECTED_VALUE = "low_expected_value"
    NOT_CHASED = "not_chased"
    STOP_DISPUTED = "stop_disputed"
    STOP_OPTOUT = "stop_optout"
    STOP_HARD_DECLINE = "stop_hard_decline"
    RETRY_CAP_REACHED = "retry_cap_reached"


class Decision(BaseModel):
    intervention: ActionType
    schedule_at: datetime | None = None
    reason_code: DecisionReason
    rule_ids: list[str] = Field(default_factory=list)

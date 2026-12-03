from __future__ import annotations

from pydantic import BaseModel, Field, ValidationError

from paisaback.domain.models import Failure, FailureClass


class DiagnosisResult(BaseModel):
    failure_class: FailureClass
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str
    classifier: str


class LLMLabel(BaseModel):
    failure_class: FailureClass
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str


class LLMClient:
    def classify_failure(self, failure: Failure) -> LLMLabel | None:  # pragma: no cover - interface
        raise NotImplementedError


class NullLLMClient(LLMClient):
    def classify_failure(self, failure: Failure) -> LLMLabel | None:
        _ = failure
        return None


RULES: list[tuple[set[str], FailureClass, float, str]] = [
    ({"insufficient_funds", "balance_low"}, FailureClass.INSUFFICIENT_FUNDS, 0.95, "rule.funds"),
    ({"bank_error", "bank_down"}, FailureClass.BANK_DOWNTIME, 0.9, "rule.bank"),
    ({"upi_pending", "upi_timeout"}, FailureClass.UPI_TIMEOUT_PENDING, 0.8, "rule.upi"),
    ({"card_expired"}, FailureClass.CARD_EXPIRED, 0.96, "rule.card_expired"),
    ({"invalid_vpa"}, FailureClass.INVALID_VPA, 0.95, "rule.invalid_vpa"),
    ({"mandate_revoked"}, FailureClass.MANDATE_REVOKED, 0.95, "rule.mandate"),
    ({"do_not_honor"}, FailureClass.DO_NOT_HONOR_REPEATED, 0.9, "rule.hard_decline"),
    ({"checkout_dropoff"}, FailureClass.CHECKOUT_ABANDONED, 0.85, "rule.checkout"),
]


def _rules_classify(failure: Failure) -> DiagnosisResult:
    lookup = " ".join(
        [
            failure.razorpay_error_code or "",
            failure.error_reason or "",
            failure.error_source or "",
        ]
    ).lower()
    for terms, klass, conf, rule_id in RULES:
        if any(term in lookup for term in terms):
            return DiagnosisResult(
                failure_class=klass,
                confidence=conf,
                rationale=f"Matched {rule_id}",
                classifier="rules",
            )
    return DiagnosisResult(
        failure_class=FailureClass.NETWORK_ERROR,
        confidence=0.35,
        rationale="No strong rule matched",
        classifier="rules",
    )


def classify_failure(
    failure: Failure,
    llm_client: LLMClient | None = None,
    llm_threshold: float = 0.7,
) -> DiagnosisResult:
    rules = _rules_classify(failure)
    if rules.confidence >= llm_threshold:
        return rules

    client = llm_client or NullLLMClient()
    label = client.classify_failure(failure)
    if label is None:
        return rules
    try:
        valid = LLMLabel.model_validate(label.model_dump())
    except ValidationError:
        return rules
    return DiagnosisResult(
        failure_class=valid.failure_class,
        confidence=valid.confidence,
        rationale=valid.rationale,
        classifier="llm",
    )

from datetime import UTC, datetime

from paisaback.diagnose.classifier import LLMClient, LLMLabel, classify_failure
from paisaback.domain.models import Failure, FailureMethod, FailureSource


class FakeLLM(LLMClient):
    def __init__(self, label: LLMLabel | None):
        self.label = label

    def classify_failure(self, failure: Failure) -> LLMLabel | None:
        _ = failure
        return self.label


def _failure(code: str | None = None, reason: str | None = None) -> Failure:
    return Failure(
        id="f1",
        merchant_id="m1",
        customer_id="c1",
        source=FailureSource.PAYMENT,
        amount_paise=10000,
        method=FailureMethod.UPI,
        razorpay_error_code=code,
        error_reason=reason,
        first_failed_at=datetime.now(UTC),
    )


def test_rules_classifier_strong_match() -> None:
    result = classify_failure(_failure(code="insufficient_funds"))
    assert result.classifier == "rules"
    assert result.failure_class.value == "insufficient_funds"


def test_llm_fallback_on_low_rules_confidence() -> None:
    llm = FakeLLM(
        LLMLabel(
            failure_class="checkout_abandoned",
            confidence=0.82,
            rationale="Observed checkout drop-off intent signal.",
        )
    )
    result = classify_failure(_failure(code="unknown"), llm_client=llm, llm_threshold=0.7)
    assert result.classifier == "llm"
    assert result.failure_class.value == "checkout_abandoned"


def test_no_key_path_falls_back_to_rules() -> None:
    result = classify_failure(_failure(code="unknown"), llm_client=FakeLLM(None), llm_threshold=0.7)
    assert result.classifier == "rules"
    assert result.confidence < 0.7

from datetime import UTC, datetime

from paisaback.config_loader import load_yaml
from paisaback.domain.models import Customer, Failure, FailureMethod, FailureSource
from paisaback.pipeline import run_pipeline
from paisaback.razorpay_adapter.client import OfflineRazorpay
from paisaback.state.store import Store


def _failure(error: str = "insufficient_funds") -> Failure:
    return Failure(
        id="fp1",
        merchant_id="m1",
        customer_id="c1",
        source=FailureSource.PAYMENT,
        amount_paise=10000,
        method=FailureMethod.UPI,
        razorpay_error_code=error,
        error_reason=error,
        first_failed_at=datetime.now(UTC),
    )


def test_pipeline_runs_and_audits(tmp_path) -> None:
    store = Store(path=str(tmp_path / "test.db"))
    result = run_pipeline(
        _failure(),
        Customer(id="c1", language_pref="en", payday_day=7),
        store=store,
        adapter=OfflineRazorpay(),
        policy_cfg=load_yaml("config/policy.yaml"),
        compliance_cfg=load_yaml("config/compliance.yaml"),
    )
    assert "decision" in result
    assert result["decision"]["reason_code"]
    assert len(store.get_audit("fp1")) >= 5

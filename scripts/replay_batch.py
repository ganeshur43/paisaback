import argparse
import csv
from datetime import UTC, datetime

from paisaback.domain.models import Customer, Failure, FailureMethod, FailureSource
from paisaback.pipeline import run_pipeline
from paisaback.razorpay_adapter.client import OfflineRazorpay
from paisaback.state.store import Store


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    store = Store("paisaback.db")
    adapter = OfflineRazorpay()
    path = f"data/sim/test_seed_{args.seed}.csv"
    processed = 0
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            failure = Failure(
                id=row["failure_id"], merchant_id=row["merchant_id"], customer_id=row["customer_id"],
                source=FailureSource(row["source"]), amount_paise=int(row["amount_paise"]),
                method=FailureMethod(row["method"]), razorpay_error_code=row["failure_class"],
                error_reason=row["failure_class"], attempt_count=int(row["attempt_count"]),
                first_failed_at=datetime.now(UTC),
            )
            customer = Customer(
                id=row["customer_id"], language_pref=row["language_pref"] or "en",
                dnd=row["dnd"] == "1", opted_out=row["opted_out"] == "1",
                payday_day=int(row["payday_day"]) if row["payday_day"] else None,
                historical_success_rate=float(row["historical_success_rate"]),
                dispute_open=row["dispute_open"] == "1",
            )
            run_pipeline(failure, customer, store, adapter)
            processed += 1
    print(f"Replayed {processed} failures from {path}")


if __name__ == "__main__":
    main()

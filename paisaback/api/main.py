from __future__ import annotations

import hashlib
import hmac
import os
from datetime import UTC, datetime

from fastapi import FastAPI, Header, HTTPException, Request

from paisaback.config_loader import load_yaml
from paisaback.domain.models import Customer, Failure, FailureMethod, FailureSource
from paisaback.pipeline import run_pipeline
from paisaback.razorpay_adapter.client import build_adapter_from_env
from paisaback.state.store import Store

app = FastAPI(title="PaisaBack API", version="0.2.0")
store = Store(path=os.getenv("DATABASE_URL", "paisaback.db").replace("sqlite:///", ""))
policy_cfg = load_yaml("config/policy.yaml")
compliance_cfg = load_yaml("config/compliance.yaml")
adapter = build_adapter_from_env()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _verify_signature(body: bytes, signature: str | None) -> bool:
    secret = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
    if not secret:
        return True
    if not signature:
        return False
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(digest, signature)


@app.post("/webhooks/razorpay")
async def ingest_razorpay_webhook(
    request: Request,
    x_razorpay_signature: str | None = Header(default=None),
) -> dict:
    body = await request.body()
    if not _verify_signature(body, x_razorpay_signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    payload = await request.json()
    event = payload.get("event", "unknown")
    # TODO(verify): exact Razorpay event names and entity shapes.
    handled = {
        "payment.failed",
        "payment.captured",
        "payment_link.paid",
        "payment_link.expired",
        "subscription.halted",
    }
    if event not in handled:
        return {"status": "ignored", "event": event}
    if event != "payment.failed":
        failure_id = f"wh_{int(datetime.now(UTC).timestamp())}"
        store.add_audit(
            event_id=f"evt_{failure_id}",
            failure_id=failure_id,
            stage="WEBHOOK",
            actor="razorpay",
            detail={"event": event, "status": "recorded"},
            at=datetime.now(UTC).isoformat(),
        )
        return {"status": "accepted", "event": event}
    failure = Failure(
        id=f"wh_{int(datetime.now(UTC).timestamp())}",
        merchant_id="m_webhook",
        customer_id="c_webhook",
        source=FailureSource.PAYMENT,
        amount_paise=int(
            payload.get("payload", {}).get("payment", {}).get("entity", {}).get("amount", 10000)
        ),
        method=FailureMethod.UPI,
        razorpay_error_code=event,
        error_reason=event,
        first_failed_at=datetime.now(UTC),
    )
    customer = Customer(id="c_webhook", language_pref="en")
    result = run_pipeline(
        failure,
        customer,
        store=store,
        adapter=adapter,
        policy_cfg=policy_cfg,
        compliance_cfg=compliance_cfg,
    )
    return {"status": "accepted", "event": event, "result": result}


@app.get("/failures")
def list_failures() -> list[dict]:
    return store.list_failures()


@app.get("/audit/{failure_id}")
def get_audit(failure_id: str) -> list[dict]:
    return store.get_audit(failure_id)


@app.post("/run-batch")
def run_batch(limit: int = 20) -> dict:
    processed = 0
    for i in range(limit):
        failure = Failure(
            id=f"batch_{i}",
            merchant_id="m_batch",
            customer_id=f"c_batch_{i}",
            source=FailureSource.PAYMENT,
            amount_paise=10000 + (i * 50),
            method=FailureMethod.UPI,
            razorpay_error_code="insufficient_funds",
            error_reason="insufficient_funds",
            first_failed_at=datetime.now(UTC),
        )
        customer = Customer(id=f"c_batch_{i}", language_pref="en", payday_day=7)
        run_pipeline(
            failure,
            customer,
            store=store,
            adapter=adapter,
            policy_cfg=policy_cfg,
            compliance_cfg=compliance_cfg,
        )
        processed += 1
    return {"status": "done", "processed": processed}


@app.get("/approvals")
def approvals() -> list[dict]:
    return store.list_approvals()


@app.post("/approvals/{approval_id}/{status}")
def set_approval(approval_id: str, status: str) -> dict[str, str]:
    store.set_approval_status(approval_id, status.upper())
    return {"status": "ok"}

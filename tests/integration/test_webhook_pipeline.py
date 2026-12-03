from fastapi.testclient import TestClient

from paisaback.api.main import app


def test_payment_failed_webhook_runs_pipeline_and_audit() -> None:
    client = TestClient(app)
    response = client.post(
        "/webhooks/razorpay",
        json={
            "event": "payment.failed",
            "payload": {"payment": {"entity": {"amount": 10000, "error_code": "BAD_REQUEST_ERROR"}}},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "accepted"
    assert body["result"]["decision"]

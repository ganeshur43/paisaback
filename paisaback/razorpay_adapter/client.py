from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Protocol

import razorpay


@dataclass(frozen=True)
class PaymentLinkResult:
    id: str
    short_url: str


class RazorpayAdapter(Protocol):
    def create_payment_link(self, reference_id: str, amount_paise: int) -> PaymentLinkResult: ...


class OfflineRazorpay:
    def create_payment_link(self, reference_id: str, amount_paise: int) -> PaymentLinkResult:
        _ = amount_paise
        return PaymentLinkResult(
            id=f"plink_{reference_id}", short_url=f"https://rzp.io/i/{reference_id}"
        )


class RealRazorpay:
    def __init__(self, key_id: str, key_secret: str) -> None:
        self.client = razorpay.Client(auth=(key_id, key_secret))

    def create_payment_link(self, reference_id: str, amount_paise: int) -> PaymentLinkResult:
        payload = {
            "amount": amount_paise,
            "currency": "INR",
            "accept_partial": False,
            "reference_id": reference_id,
            "description": "PaisaBack recovery link",
        }
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # TODO(verify): add callback_url and expiry fields after final field verification with Razorpay docs.
                data = self.client.payment_link.create(payload)
                return PaymentLinkResult(id=data["id"], short_url=data["short_url"])
            except Exception:
                if attempt == max_retries - 1:
                    raise
                time.sleep(2**attempt)
        raise RuntimeError("unreachable")


def build_adapter_from_env() -> RazorpayAdapter:
    mode = os.getenv("RAZORPAY_MODE", "offline").lower()
    if mode == "real":
        key_id = os.getenv("RAZORPAY_KEY_ID", "")
        key_secret = os.getenv("RAZORPAY_KEY_SECRET", "")
        if not key_id or not key_secret:
            raise RuntimeError("RAZORPAY_MODE=real requires test credentials in environment.")
        return RealRazorpay(key_id=key_id, key_secret=key_secret)
    return OfflineRazorpay()

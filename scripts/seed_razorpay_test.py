from __future__ import annotations

import os


def main() -> None:
    key_id = os.getenv("RAZORPAY_KEY_ID", "")
    key_secret = os.getenv("RAZORPAY_KEY_SECRET", "")
    if not key_id or not key_secret:
        print("Razorpay test setup:")
        print("1. Copy .env.example to .env and add test-mode RAZORPAY_KEY_ID/SECRET.")
        print("2. Set RAZORPAY_MODE=real and RAZORPAY_WEBHOOK_SECRET.")
        print("3. Use Razorpay test card/UPI methods only; no live keys.")
        print("No real request was sent; offline mode is active.")
        return
    print("Test-mode keys detected. TODO(verify): create an order/payment link using test card/UPI payloads.")
    print("No live payment was initiated.")


if __name__ == "__main__":
    main()

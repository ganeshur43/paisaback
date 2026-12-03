
# paisaback
# PaisaBack

PaisaBack is a Razorpay-native AI revenue recovery agent for failed payments, failed subscription debits, abandoned checkouts, and overdue invoices.

## Status
This repository currently contains **Phase 0 scaffold** with:
- project structure
- core domain/state/policy/guardrails building blocks
- initial API app wiring
- baseline unit/property tests

## Quickstart
1. `python -m venv .venv`
2. `.venv\Scripts\activate`
3. `pip install -e .[dev]`
4. `make test`
5. `make demo`

## Notes
- Test-mode/offline setup only.
- Compliance settings are assumptions and must be verified against current regulations.

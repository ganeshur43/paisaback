
# paisaback
# PaisaBack

PaisaBack is a Razorpay-native AI recovery agent for failed payments, subscription debits, abandoned checkouts, and overdue invoices. It diagnoses failure classes, selects policy ladders, applies compliance guardrails, executes idempotent actions, and emits an explainable audit chain.

PaisaBack is a Razorpay-native AI revenue recovery agent for failed payments, failed subscription debits, abandoned checkouts, and overdue invoices.

## Status
The implementation includes policy, guardrails, messaging, offline/real adapters, webhook API, evaluation, and dashboard:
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

## Architecture

```mermaid
flowchart LR
  E[Razorpay event] --> D[Diagnose]
  D --> P[Policy]
  P --> G[Guardrails]
  G -->|allow| X[Actions/outbox]
  G -->|approve/block| H[Approval/outcome]
  X --> S[State machine]
  H --> S
  S --> A[SQLite audit]
  A --> API[API/dashboard]
```

## Quickstart
1. `python -m venv .venv`
2. `.venv\Scripts\activate`
3. `pip install -e .[dev]`
4. `make lint test eval`
5. `make demo`

## Evaluation (from docs/results.json)
| Strategy | Rs recovered (mean) | 95% CI | Count recovery rate |
|---|---:|---:|---:|
| B0 | 0.00 | [0.00, 0.00] | 0.00% |
| B1 | 30,552.26 | [29,165.93, 31,938.59] | 53.00% |
| B2 | 36,592.46 | [34,794.65, 38,390.27] | 64.00% |
| Agent | 33,119.35 | [31,484.05, 34,754.65] | 58.00% |

See [results](docs/results.md) for ablations and loss segments.

## Audit-log sample (real SQLite replay)
```json
{"failure_id":"wh_1796325519","stage":"DIAGNOSE","actor":"rules","detail":{"class":"network_error","confidence":"0.35"}}
{"failure_id":"wh_1796325519","stage":"DECIDE","actor":"policy","detail":{"intervention":"RETRY_SAME","reason":"policy_ladder","rules":["ladder.network_error.retry_same"]}}
{"failure_id":"wh_1796325519","stage":"GUARDRAIL","actor":"guardrails","detail":{"result":"Block"}}
```

## Real vs simulated
| Component | Status |
|---|---|
| Policy, guardrails, state machine, SQLite audit | Real deterministic implementation |
| Synthetic failures/evaluation | Simulated; 10 seeded held-out runs |
| Razorpay SDK adapter | Implemented; real calls require test credentials |
| Offline Razorpay fake/outbox delivery | Mock/simulated |
| Webhook HMAC | Implemented; exact provider payload names TODO(verify) |
| LLM drafting/classification fallback | Null LLM default; provider integration TODO(verify) |

## Limitations
- Compliance values are assumptions and require legal/regulatory verification.
- Evaluation is synthetic and should not be treated as production uplift evidence.
- Real test-mode seed script is intentionally blocked without `.env` credentials.
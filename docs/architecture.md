# Architecture

# Architecture

```mermaid
flowchart LR
  R[Razorpay webhook/payment event] --> I[Ingest]
  I --> D[Diagnosis]
  D --> P[Policy ladder]
  P --> G[Guardrails]
  G -->|allow| A[Idempotent actions/outbox]
  G -->|approve/block| H[Approval/blocked outcome]
  A --> S[State machine]
  H --> S
  S --> AU[Append-only SQLite audit]
  AU --> DB[Dashboard/API]
```


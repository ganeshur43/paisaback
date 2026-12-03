# Pitch Script

# PaisaBack 5-Minute Pitch

- **0:00-0:30 Problem:** failed payments and repeated, unsafe chasing; show the risk-to-recovery funnel.
- **0:30-1:15 Architecture:** explain diagnose → policy → guardrails → action → audit.
- **1:15-2:15 Demo:** open Overview, then replay a batch; show Rs recovered and baseline comparison.
- **2:15-3:15 Audit:** open Failure explorer, select `wh_1796325519`, and follow DETECT → DIAGNOSE → DECIDE → GUARDRAIL → OUTCOME.
- **3:15-4:00 Guardrails:** show block/approval behavior, opt-out persistence, quiet hours, and no-dispute action.
- **4:00-4:35 Results:** cite `docs/results.json`; explain 10 held-out seeds and CIs.
- **4:35-5:00 Limits:** clearly state the adapter, simulator, and compliance assumptions are not production Razorpay or legal validation.

## Demo click-path
1. Run `make demo`.
2. Open Streamlit.
3. View Overview and baseline comparison.
4. Open Failure explorer and Audit tabs.
5. Show Guardrail blocks and Approvals.


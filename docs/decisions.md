# Decisions

## 2026-12-03
- Implemented Phase 1 plotting with Pillow PNG generation instead of Matplotlib to avoid adding new dependencies.
- Kept diagnosis LLM support behind `LLMClient` + `NullLLMClient`; default path is deterministic rules-only fallback.
- Treated missing environment `make` binary as an execution-environment issue; validated equivalent commands directly (`pytest`, `ruff`).
- Used deterministic offline Razorpay and Pillow-only charts; real provider and NumPy compatibility remain explicitly simulated or TODO(verify).

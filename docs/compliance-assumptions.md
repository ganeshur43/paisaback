# Compliance Assumptions

| Assumed rule | Configuration | Current location | Verify before use |
|---|---|---|---|
| Max 4 attempts per failure | `retry.max_attempts_per_failure` | `config/compliance.yaml` | RBI/Razorpay retry and merchant policies |
| Max 3 mandate attempts | `retry.max_attempts_per_mandate` | `config/compliance.yaml` | Mandate/debit operating rules |
| 24-hour pre-debit notice | `pre_debit.min_lead_hours` | `config/compliance.yaml` | Current RBI/NPCI mandate guidance |
| 09:00-21:00 IST contact window | `contact.timezone` and window logic | `config/compliance.yaml`, `guardrails/checker.py` | TRAI/DLT consent and communication rules |
| Max 4 contacts per customer / 7 days | `contact.max_contacts_per_customer_7d` | `config/compliance.yaml` | Consent, DND, and campaign limits |
| Opt-out/DND blocks all contact | `stop.opt_out_or_dnd` | `guardrails/checker.py` | DLT opt-out handling and channel requirements |
| INR 20,000 approval threshold | `approval.high_amount_threshold_paise` | `config/compliance.yaml` | Merchant risk and AFA policy |
| Messages require merchant and opt-out text | `messaging.forbidden_phrases` | `messaging/service.py`, `guardrails/checker.py` | DLT templates and truthful urgency rules |

These are implementation assumptions, not legal advice.


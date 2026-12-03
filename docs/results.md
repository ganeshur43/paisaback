# Evaluation Results

All metrics are from 10 held-out seeds (60% split).

| Strategy | Rs recovered (mean) | 95% CI | Count rate | B1? |
|---|---:|---:|---:|---|
| B0 | Rs 0.00 | [0.00, 0.00] | 0.00% |  |
| B1 | Rs 30,552.26 | [29,165.93, 31,938.59] | 53.00% | baseline |
| B2 | Rs 36,592.46 | [34,794.65, 38,390.27] | 64.00% |  |
| agent | Rs 33,119.35 | [31,484.05, 34,754.65] | 58.00% |  |
| agent_no_diagnosis | Rs 33,119.35 | [31,484.05, 34,754.65] | 58.00% |  |
| agent_no_payday | Rs 33,119.35 | [31,484.05, 34,754.65] | 58.00% |  |
| agent_no_hinglish | Rs 33,119.35 | [31,484.05, 34,754.65] | 58.00% |  |

## Ablations

- agent_no_diagnosis: Rs 33,119.35
- agent_no_payday: Rs 33,119.35
- agent_no_hinglish: Rs 33,119.35

## Where the agent loses

- insufficient_funds: B1 met or exceeded agent in 79 sampled failure(s).
- network_error: B1 met or exceeded agent in 46 sampled failure(s).
- upi_timeout_pending: B1 met or exceeded agent in 44 sampled failure(s).
- checkout_abandoned: B1 met or exceeded agent in 38 sampled failure(s).
- bank_downtime: B1 met or exceeded agent in 36 sampled failure(s).
- issuer_declined_temporary: B1 met or exceeded agent in 27 sampled failure(s).
- card_expired: B1 met or exceeded agent in 23 sampled failure(s).
- 3ds_not_completed: B1 met or exceeded agent in 20 sampled failure(s).
- customer_cancelled_intent_to_pay: B1 met or exceeded agent in 19 sampled failure(s).
- daily_limit_exceeded: B1 met or exceeded agent in 18 sampled failure(s).
- disputed: B1 met or exceeded agent in 16 sampled failure(s).
- do_not_honor_repeated: B1 met or exceeded agent in 16 sampled failure(s).
- invalid_vpa: B1 met or exceeded agent in 15 sampled failure(s).
- mandate_revoked: B1 met or exceeded agent in 13 sampled failure(s).
- card_stolen_or_lost: B1 met or exceeded agent in 7 sampled failure(s).
- account_closed: B1 met or exceeded agent in 3 sampled failure(s).
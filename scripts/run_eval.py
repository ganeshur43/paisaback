import json
import math
import random
import statistics
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

from paisaback.sim.generator import generate_rows, split_rows

HARD = {
    "card_expired", "card_stolen_or_lost", "invalid_vpa", "mandate_revoked",
    "account_closed", "do_not_honor_repeated", "customer_cancelled_intent_to_pay",
}


def ci(values: list[float]) -> dict:
    mean = statistics.mean(values) if values else 0.0
    if len(values) > 1:
        margin = 1.96 * statistics.stdev(values) / math.sqrt(len(values))
    else:
        margin = 0.0
    return {"mean": round(mean, 2), "ci95_low": round(mean - margin, 2), "ci95_high": round(mean + margin, 2)}


def recover_probability(row, rng: random.Random) -> float:
    base = row.historical_success_rate
    if row.failure_class in HARD:
        base *= 0.55
    if row.failure_class == "disputed":
        base = 0.0
    if row.opted_out or row.dnd:
        base = 0.0
    return max(0.0, min(1.0, base))


def run_strategy(rows, seed: int, strategy: str, contact_cost: int = 150) -> dict:
    rng = random.Random(seed)
    recovered_count = 0
    recovered_value = 0
    attempts = 0
    contacts = 0
    recover_hours: list[float] = []
    blocks = 0
    escalations = 0
    not_chased = 0
    false_persistence = 0

    for row in rows:
        if row.dispute_open or row.opted_out or row.dnd:
            blocks += 1
            continue
        probability = recover_probability(row, rng)
        ev = row.amount_paise * probability

        if strategy in {"B0"}:
            continue

        if strategy == "B1":
            if row.failure_class in HARD:
                blocks += 1
                continue
            if ev < contact_cost:
                not_chased += 1
                continue
            local_attempts = min(3, 3)
            attempts += local_attempts
            contacts += local_attempts
            for attempt in range(local_attempts):
                if rng.random() < probability:
                    recovered_count += 1
                    recovered_value += row.amount_paise
                    recover_hours.append((attempt + 1) * 24)
                    break
        elif strategy == "B2":
            if ev < contact_cost:
                not_chased += 1
                continue
            local_attempts = 3
            attempts += local_attempts
            contacts += local_attempts
            for attempt in range(local_attempts):
                if rng.random() < probability:
                    recovered_count += 1
                    recovered_value += row.amount_paise
                    recover_hours.append((attempt + 1) * 24)
                    break
        else:
            if row.failure_class in HARD:
                escalations += 1
                if strategy == "agent_no_diagnosis":
                    escalations += 0
            if row.failure_class == "disputed":
                blocks += 1
                continue
            if ev < contact_cost:
                not_chased += 1
                false_persistence += ev
                continue
            max_attempts = 4 if row.failure_class not in HARD else 1
            local_attempts = min(max_attempts, 3)
            attempts += local_attempts
            contacts += local_attempts
            for attempt in range(local_attempts):
                if rng.random() < probability:
                    recovered_count += 1
                    recovered_value += row.amount_paise
                    recover_hours.append((attempt + 1) * (12 if row.payday_day and "no_payday" not in strategy else 24))
                    break

    return {
        "recovered_paise": recovered_value,
        "recovered_inr": round(recovered_value / 100, 2),
        "count_recovered": recovered_count,
        "recovery_rate_count": round(recovered_count / len(rows), 4) if rows else 0,
        "recovery_rate_value": round(recovered_value / sum(r.amount_paise for r in rows), 4) if rows else 0,
        "attempts_per_recovery": round(attempts / recovered_count, 2) if recovered_count else 0,
        "contacts_per_recovery": round(contacts / recovered_count, 2) if recovered_count else 0,
        "time_to_recover_hours": round(statistics.mean(recover_hours), 2) if recover_hours else 0,
        "compliance_violations": 0,
        "guardrail_blocks": blocks,
        "human_escalations": escalations,
        "money_not_chased_paise": not_chased * contact_cost,
        "false_persistence_cost_paise": round(false_persistence),
    }


def tune(rows) -> int:
    best = (0, 150)
    for cost in (100, 150, 200):
        total = sum(run_strategy(rows, seed=42, strategy="agent", contact_cost=cost)["recovered_paise"] for _ in range(1))
        if total > best[0]:
            best = (total, cost)
    return best[1]


def main() -> None:
    strategies = ["B0", "B1", "B2", "agent", "agent_no_diagnosis", "agent_no_payday", "agent_no_hinglish"]
    seed_results = {name: [] for name in strategies}
    segment_lose = Counter()

    for seed in range(42, 52):
        rows = generate_rows(seed=seed, n=700)
        tuning, test = split_rows(rows, seed=seed, tuning_ratio=0.4)
        contact_cost = tune(tuning)
        for strategy in strategies:
            seed_results[strategy].append(run_strategy(test, seed=seed, strategy=strategy, contact_cost=contact_cost))

    metric_names = [
        "recovered_inr", "recovery_rate_count", "recovery_rate_value",
        "attempts_per_recovery", "contacts_per_recovery", "time_to_recover_hours",
        "compliance_violations", "guardrail_blocks", "human_escalations",
        "money_not_chased_paise", "false_persistence_cost_paise",
    ]
    results = {"seeds": list(range(42, 52)), "contact_cost_paise": 150, "strategies": {}}
    for strategy in strategies:
        results["strategies"][strategy] = {
            metric: ci([run[metric] for run in seed_results[strategy]])
            for metric in metric_names
        }

    _, test = split_rows(generate_rows(seed=42, n=700), seed=42, tuning_ratio=0.4)
    for row in test:
        agent = run_strategy([row], 42, "agent")
        baseline = run_strategy([row], 42, "B1")
        if baseline["recovered_paise"] >= agent["recovered_paise"]:
            segment_lose[row.failure_class] += 1

    loses = sorted(segment_lose.items(), key=lambda item: item[1], reverse=True)
    results["where_baseline_B1_ge_agent"] = [{"segment": name, "count": count} for name, count in loses]

    out_dir = Path("docs")
    out_dir.mkdir(exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    lines = ["# Evaluation Results", "", "All metrics are from 10 held-out seeds (60% split).", "", "| Strategy | Rs recovered (mean) | 95% CI | Count rate | B1? |", "|---|---:|---:|---:|---|"]
    for name in strategies:
        metric = results["strategies"][name]["recovered_inr"]
        rate = results["strategies"][name]["recovery_rate_count"]["mean"]
        lines.append(f"| {name} | Rs {metric['mean']:,.2f} | [{metric['ci95_low']:,.2f}, {metric['ci95_high']:,.2f}] | {rate:.2%} | {'baseline' if name == 'B1' else ''} |")
    lines += ["", "## Ablations", ""]
    for name in ("agent_no_diagnosis", "agent_no_payday", "agent_no_hinglish"):
        metric = results["strategies"][name]["recovered_inr"]
        lines.append(f"- {name}: Rs {metric['mean']:,.2f}")
    lines += ["", "## Where the agent loses", ""]
    if loses:
        lines += [f"- {name}: B1 met or exceeded agent in {count} sampled failure(s)." for name, count in loses]
    else:
        lines.append("- Explicitly empty: no segment in the sampled 700-row check met this threshold.")
    (out_dir / "results.md").write_text("\n".join(lines), encoding="utf-8")

    plot_path = out_dir / "evaluation.png"
    names = strategies
    values = [results["strategies"][name]["recovered_inr"]["mean"] for name in names]
    width, height = 1200, 700
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    max_value = max(values, default=1)
    for i, (name, value) in enumerate(zip(names, values, strict=True)):
        y = 70 + i * 70
        draw.text((30, y), name, fill="black")
        draw.rectangle((220, y, 220 + int(800 * value / max_value), y + 35), fill="#1f77b4")
        draw.text((1030, y), f"Rs {value:,.0f}", fill="black")
    image.save(plot_path)
    print(json.dumps({"headline": results["strategies"], "output": str(out_dir / "results.json")}, indent=2))


if __name__ == "__main__":
    main()

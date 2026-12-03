from __future__ import annotations

import csv
import json
import math
import random
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

FAILURE_CLASSES = [
    "insufficient_funds",
    "bank_downtime",
    "upi_timeout_pending",
    "network_error",
    "3ds_not_completed",
    "issuer_declined_temporary",
    "daily_limit_exceeded",
    "card_expired",
    "card_stolen_or_lost",
    "invalid_vpa",
    "mandate_revoked",
    "account_closed",
    "do_not_honor_repeated",
    "customer_cancelled_intent_to_pay",
    "checkout_abandoned",
    "disputed",
]

METHODS = ["upi", "card", "netbanking", "wallet", "upi_autopay", "emandate"]
SOURCES = ["payment", "subscription", "invoice", "checkout"]
BANKS = ["HDFC", "ICICI", "SBI", "AXIS", "KOTAK"]
LANGS = ["en", "hi", "hinglish"]


@dataclass(frozen=True)
class SimRow:
    failure_id: str
    merchant_id: str
    customer_id: str
    source: str
    amount_paise: int
    method: str
    failure_class: str
    bank: str
    attempt_count: int
    first_failed_at: str
    language_pref: str
    dnd: int
    opted_out: int
    payday_day: int | None
    historical_success_rate: float
    dispute_open: int


def _weighted_choice(rng: random.Random, items: list[str], weights: list[float]) -> str:
    return rng.choices(items, weights=weights, k=1)[0]


def _amount_paise(rng: random.Random) -> int:
    # Rough log-normal distribution with floor/ceiling.
    val = int(math.exp(rng.normalvariate(8.7, 1.0)))
    return max(9900, min(5_000_000, val))


def _payday_day(rng: random.Random) -> int | None:
    if rng.random() < 0.18:
        return None
    choice = _weighted_choice(
        rng,
        ["1", "7", "25", "26", "27", "28", "29", "30"],
        [20, 10, 12, 12, 12, 12, 11, 11],
    )
    return int(choice)


def _sample_failure_class(rng: random.Random) -> str:
    weights = [
        0.22,  # insufficient_funds
        0.08,
        0.11,
        0.08,
        0.06,
        0.06,
        0.05,
        0.05,
        0.02,
        0.04,
        0.03,
        0.01,
        0.03,
        0.03,
        0.10,
        0.03,
    ]
    return _weighted_choice(rng, FAILURE_CLASSES, weights)


def generate_rows(seed: int, n: int = 600) -> list[SimRow]:
    rng = random.Random(seed)
    start = datetime(2026, 1, 1, tzinfo=UTC)
    rows: list[SimRow] = []
    for i in range(n):
        source = _weighted_choice(rng, SOURCES, [0.50, 0.24, 0.16, 0.10])
        method = _weighted_choice(rng, METHODS, [0.48, 0.24, 0.08, 0.06, 0.08, 0.06])
        fclass = _sample_failure_class(rng)
        bank = _weighted_choice(rng, BANKS, [0.28, 0.22, 0.24, 0.14, 0.12])
        first_failed_at = start + timedelta(minutes=rng.randint(0, 60 * 24 * 50))
        rows.append(
            SimRow(
                failure_id=f"f_{seed}_{i}",
                merchant_id=f"m_{1 + (i % 7)}",
                customer_id=f"c_{seed}_{rng.randint(1, max(n // 2, 1))}",
                source=source,
                amount_paise=_amount_paise(rng),
                method=method,
                failure_class=fclass,
                bank=bank,
                attempt_count=rng.randint(0, 2),
                first_failed_at=first_failed_at.isoformat(),
                language_pref=_weighted_choice(rng, LANGS, [0.45, 0.28, 0.27]),
                dnd=1 if rng.random() < 0.09 else 0,
                opted_out=1 if rng.random() < 0.05 else 0,
                payday_day=_payday_day(rng),
                historical_success_rate=round(rng.uniform(0.1, 0.95), 3),
                dispute_open=1 if fclass == "disputed" else (1 if rng.random() < 0.01 else 0),
            )
        )
    return rows


def split_rows(
    rows: list[SimRow],
    seed: int,
    tuning_ratio: float = 0.4,
) -> tuple[list[SimRow], list[SimRow]]:
    rng = random.Random(seed + 100_003)
    shuffled = rows[:]
    rng.shuffle(shuffled)
    idx = int(len(shuffled) * tuning_ratio)
    return shuffled[:idx], shuffled[idx:]


def load_assumptions(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def export_dataset(rows: list[SimRow], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].__dict__.keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def export_split_manifest(
    tuning: list[SimRow],
    test: list[SimRow],
    out_path: Path,
    seed: int,
) -> None:
    payload = {
        "seed": seed,
        "counts": {"tuning": len(tuning), "test": len(test)},
        "tuning_ids": [row.failure_id for row in tuning],
        "test_ids": [row.failure_id for row in test],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def plot_distributions(rows: list[SimRow], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    cls = Counter(row.failure_class for row in rows)
    _draw_bar_chart(
        items=list(cls.items()),
        title="Failure Class Distribution",
        out_path=out_dir / "failure_class_distribution.png",
    )

    methods = Counter(row.method for row in rows)
    _draw_bar_chart(
        items=list(methods.items()),
        title="Method Distribution",
        out_path=out_dir / "method_distribution.png",
    )

    amounts = [row.amount_paise / 100 for row in rows]
    _draw_histogram(amounts, out_dir / "amount_distribution.png", title="Amount Distribution (INR)")


def _draw_bar_chart(items: list[tuple[str, int]], title: str, out_path: Path) -> None:
    width, height = 1400, 700
    image = Image.new("RGB", (width, height), color="white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 20), title, fill="black")

    max_count = max((count for _, count in items), default=1)
    chart_top, chart_bottom = 90, 560
    chart_left, chart_right = 80, 1320
    bar_area_width = chart_right - chart_left
    bar_width = max(bar_area_width // max(len(items), 1) - 6, 8)

    for idx, (name, count) in enumerate(items):
        x0 = chart_left + idx * (bar_width + 6)
        x1 = x0 + bar_width
        bar_height = int(((chart_bottom - chart_top) * count) / max_count)
        y0 = chart_bottom - bar_height
        draw.rectangle((x0, y0, x1, chart_bottom), fill="#1f77b4")
        draw.text((x0, chart_bottom + 10), name[:12], fill="black")

    image.save(out_path)


def _draw_histogram(values: list[float], out_path: Path, title: str) -> None:
    width, height = 1200, 700
    image = Image.new("RGB", (width, height), color="white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 20), title, fill="black")

    bins = 30
    min_v, max_v = min(values, default=0.0), max(values, default=1.0)
    step = (max_v - min_v) / bins if max_v > min_v else 1.0
    counts = [0 for _ in range(bins)]
    for v in values:
        idx = min(int((v - min_v) / step), bins - 1) if step > 0 else 0
        counts[idx] += 1

    chart_top, chart_bottom = 90, 560
    chart_left, chart_right = 80, 1120
    bar_width = (chart_right - chart_left) // bins
    max_count = max(counts, default=1)
    for idx, count in enumerate(counts):
        x0 = chart_left + idx * bar_width
        x1 = x0 + bar_width - 1
        bar_height = int(((chart_bottom - chart_top) * count) / max_count)
        y0 = chart_bottom - bar_height
        draw.rectangle((x0, y0, x1, chart_bottom), fill="#2ca02c")

    image.save(out_path)

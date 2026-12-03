from pathlib import Path

from paisaback.sim.generator import generate_rows, plot_distributions, split_rows


def test_generator_is_deterministic_for_seed() -> None:
    rows_a = generate_rows(seed=101, n=620)
    rows_b = generate_rows(seed=101, n=620)
    assert [row.failure_id for row in rows_a] == [row.failure_id for row in rows_b]
    assert [row.amount_paise for row in rows_a[:10]] == [row.amount_paise for row in rows_b[:10]]


def test_generator_produces_600_plus_and_split_ratio() -> None:
    rows = generate_rows(seed=7, n=650)
    tuning, test = split_rows(rows, seed=7, tuning_ratio=0.4)
    assert len(rows) >= 600
    assert len(tuning) == 260
    assert len(test) == 390


def test_distribution_plots_created(tmp_path: Path) -> None:
    rows = generate_rows(seed=5, n=620)
    plot_distributions(rows, tmp_path)
    assert (tmp_path / "failure_class_distribution.png").exists()
    assert (tmp_path / "method_distribution.png").exists()
    assert (tmp_path / "amount_distribution.png").exists()

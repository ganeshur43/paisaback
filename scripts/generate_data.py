from __future__ import annotations

import argparse
from pathlib import Path

from paisaback.sim.generator import (
    export_dataset,
    export_split_manifest,
    generate_rows,
    plot_distributions,
    split_rows,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate seeded PaisaBack simulation data.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--rows", type=int, default=700)
    parser.add_argument("--out-dir", type=Path, default=Path("data/sim"))
    args = parser.parse_args()

    rows = generate_rows(seed=args.seed, n=args.rows)
    tuning, test = split_rows(rows, seed=args.seed, tuning_ratio=0.4)

    export_dataset(rows, args.out_dir / f"failures_seed_{args.seed}.csv")
    export_dataset(tuning, args.out_dir / f"tuning_seed_{args.seed}.csv")
    export_dataset(test, args.out_dir / f"test_seed_{args.seed}.csv")
    export_split_manifest(
        tuning,
        test,
        args.out_dir / f"split_seed_{args.seed}.json",
        seed=args.seed,
    )
    plot_distributions(rows, args.out_dir / "plots")
    print(
        "Generated "
        f"{len(rows)} rows; tuning={len(tuning)} test={len(test)} "
        f"at {args.out_dir.as_posix()}"
    )


if __name__ == "__main__":
    main()

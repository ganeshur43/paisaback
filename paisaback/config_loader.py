from __future__ import annotations

from pathlib import Path

import yaml


def load_yaml(path: str) -> dict:
    with Path(path).open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)

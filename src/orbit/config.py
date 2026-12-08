"""Load config/orbit.yaml."""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path
import yaml

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "orbit.yaml"


@lru_cache(None)
def load() -> dict:
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)


def candidates() -> list[str]:
    c = load()["candidates"]
    return list(dict.fromkeys(c.get("sp500_chips", []) + c.get("foreign_chips", [])))

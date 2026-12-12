"""Loads the framework's JSON data files from src/data/.

    test_data.json  input values and expected messages used by the scenarios

Each file is read once and cached.
"""
import json
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"  # src/utils/data_loader.py -> src/data


@lru_cache(maxsize=None)
def load_json(name: str) -> dict:
    """Parsed contents of src/data/<name>.json (cached)."""
    path = DATA_DIR / f"{name}.json"
    with path.open(encoding="utf-8") as f:
        return json.load(f)

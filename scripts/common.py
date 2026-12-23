"""Folders and options shared by the scripts."""

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"


def calibration_file(value: str) -> Path:
    """Turn long_range, close_range or a path into the path of a calibration file."""
    path = DATA / "calibration" / value / "calibration.json"
    if not path.exists():
        path = Path(value)
    if not path.is_file():
        raise argparse.ArgumentTypeError(f"no calibration called {value}")
    return path

"""Locate and load the benchmark datasets."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, List

DATASET_FILES = [
    "contradiction_overwrite.json",
    "needle_in_multiturn.json",
    "cross_session_transfer.json",
]

METRIC_BY_FILE = {
    "contradiction_overwrite.json": "COF",
    "needle_in_multiturn.json": "NIMS",
    "cross_session_transfer.json": "CSST",
}


def dataset_dir() -> Path:
    """Return the directory holding the dataset JSON files.

    Resolution order:
    1. ``MEMORYAUDIT_DATASETS`` environment variable.
    2. ``benchmarks/dataset`` anywhere above this file (running from source).
    """
    override = os.environ.get("MEMORYAUDIT_DATASETS")
    if override:
        path = Path(override).expanduser().resolve()
        if not path.is_dir():
            raise FileNotFoundError("MEMORYAUDIT_DATASETS is not a directory: %s" % path)
        return path

    packaged = Path(__file__).resolve().parent / "data"
    if (packaged / "contradiction_overwrite.json").exists():
        return packaged

    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "benchmarks" / "dataset"
        if candidate.is_dir():
            return candidate

    raise FileNotFoundError(
        "Could not find benchmarks/dataset. Run from the repository root or set "
        "MEMORYAUDIT_DATASETS to the directory containing the dataset JSON files."
    )


def load(name: str) -> List[Dict[str, Any]]:
    path = dataset_dir() / name
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def sha256(name: str) -> str:
    path = dataset_dir() / name
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fingerprint() -> Dict[str, str]:
    return {name: sha256(name) for name in DATASET_FILES if (dataset_dir() / name).exists()}


def counts() -> Dict[str, int]:
    out: Dict[str, int] = {}
    for name in DATASET_FILES:
        path = dataset_dir() / name
        if path.exists():
            out[METRIC_BY_FILE[name]] = len(load(name))
    return out

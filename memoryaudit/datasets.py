"""Locate and load the benchmark datasets."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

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

#: VSCE is a benchmark-suite feature that needs its verifier scripts, so it is
#: canonical-only (not shipped inside the wheel).
VSCE_FILE = "verbal_self_correction.json"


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
            raise FileNotFoundError(f"MEMORYAUDIT_DATASETS is not a directory: {path}")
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


def vsce_path() -> Optional[Path]:
    """Return the canonical VSCE dataset path, or None when unavailable.

    VSCE verifiers are executable files under ``benchmarks/verifiers``; the
    installed wheel intentionally ships only the memory datasets. Run VSCE from
    a source checkout (or point ``MEMORYAUDIT_DATASETS`` at a directory that
    contains both the JSON and a compatible verifier setup).
    """
    candidates = [
        dataset_dir() / VSCE_FILE,
        Path(__file__).resolve().parent.parent / "benchmarks" / "dataset" / VSCE_FILE,
    ]
    for path in candidates:
        if path.exists():
            return path
    return None


def load_vsce() -> List[Dict[str, Any]]:
    path = vsce_path()
    if path is None:
        raise FileNotFoundError(
            "VSCE dataset not found. VSCE requires a source checkout because its "
            "verifier scripts live in benchmarks/verifiers; use --metric COF/NIMS/CSST "
            "with an installed package, or run from the repository root."
        )
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def vsce_sha256() -> Optional[str]:
    path = vsce_path()
    if path is None:
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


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

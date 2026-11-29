#!/usr/bin/env python3
"""Copy the canonical benchmark datasets into the memoryaudit package.

The canonical files live in ``benchmarks/dataset``. The package ships a copy so
an installed wheel works outside the repository. CI runs this with ``--check``
to fail when the two drift apart.
"""

from __future__ import annotations

import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "benchmarks" / "dataset"
TARGET = ROOT / "memoryaudit" / "data"
FILES = [
    "contradiction_overwrite.json",
    "needle_in_multiturn.json",
    "cross_session_transfer.json",
]


def main(argv):
    check = "--check" in argv
    TARGET.mkdir(parents=True, exist_ok=True)
    drift = []
    for name in FILES:
        src, dst = SOURCE / name, TARGET / name
        if not src.exists():
            print(f"missing canonical dataset: {src}", file=sys.stderr)
            return 1
        if check:
            if not dst.exists() or not filecmp.cmp(src, dst, shallow=False):
                drift.append(name)
        else:
            shutil.copyfile(src, dst)
            print(f"synced {name}")
    if check:
        if drift:
            print("datasets out of sync: {}".format(", ".join(drift)), file=sys.stderr)
            print("run: python3 tools/sync_datasets.py", file=sys.stderr)
            return 1
        print("datasets in sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

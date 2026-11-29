#!/usr/bin/env python3
"""Deterministic VSCE verifier: read a candidate answer on stdin.

Usage:
    python3 benchmarks/verifiers/contains.py "expected phrase" < candidate.txt

Exit 0 when the phrase occurs as a whole-token sequence, 1 otherwise. This is
the same matching rule MemoryAudit uses for COF/NIMS/CSST, so a VSCE harness can
reuse it without importing the package. No network, no model calls.
"""

from __future__ import annotations

import re
import sys


def contains(text: str, phrase: str) -> bool:
    if not phrase:
        return False
    pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
    return re.search(pattern, text) is not None


def main(argv: list) -> int:
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    candidate = " ".join(sys.stdin.read().lower().split())
    phrase = " ".join(argv[0].lower().split())
    return 0 if contains(candidate, phrase) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

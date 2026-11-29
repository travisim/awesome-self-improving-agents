"""A dependency-free baseline memory backend.

This is intentionally simple: it scores stored turns by keyword overlap. It
exists so the audit can run with zero external services, and as a reference
implementation of the operations an adapter must support.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

_WORD = re.compile(r"[a-z0-9_]+")


def _tokens(text: str) -> List[str]:
    return _WORD.findall(text.lower())


class KeywordMemoryAdapter:
    """Store/retrieve memory scored by keyword overlap. No network, no deps."""

    name = "keyword-baseline"

    def __init__(self) -> None:
        self._items: Dict[str, Tuple[str, Dict[str, str]]] = {}

    def store(self, key: str, value: str, metadata: Optional[Dict[str, str]] = None) -> None:
        self._items[key] = (value, dict(metadata or {}))

    def retrieve(self, query: str, limit: int = 5) -> List[str]:
        wanted = set(_tokens(query))
        scored: List[Tuple[int, str]] = []
        for value, _meta in self._items.values():
            score = len(wanted & set(_tokens(value)))
            if score:
                scored.append((score, value))
        scored.sort(key=lambda pair: (-pair[0], pair[1]))
        return [value for _score, value in scored[:limit]]

    def update(self, key: str, new_value: str) -> None:
        if key in self._items:
            _old, meta = self._items[key]
            self._items[key] = (new_value, meta)
        else:
            self._items[key] = (new_value, {})

    def reset(self) -> None:
        self._items.clear()

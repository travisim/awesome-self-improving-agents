"""Registered benchmark adapters backed by the real vendor wrappers.

The SDKs are imported lazily by ``memoryaudit.adapters`` when an adapter is
instantiated, so ``--list-adapters`` works without any vendor package installed.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .base import AdapterCapabilities, MemoryAdapter, register_adapter


class _VendorBridge(MemoryAdapter):
    """Delegate the four benchmark operations to a memoryaudit backend."""

    backend: str = ""

    def __init__(self, **kwargs: object) -> None:
        from memoryaudit.adapters import build_adapter

        self._backend = build_adapter(self.backend, **kwargs)

    def store(self, key: str, value: str, metadata: Optional[Dict[str, str]] = None) -> None:
        self._backend.store(key, value, metadata)

    def retrieve(self, query: str, limit: int = 5) -> List[str]:
        return self._backend.retrieve(query, limit)

    def update(self, key: str, new_value: str) -> None:
        self._backend.update(key, new_value)

    def reset(self) -> None:
        self._backend.reset()


@register_adapter
class Mem0Adapter(_VendorBridge):
    name = "mem0"
    backend = "mem0"
    capabilities = AdapterCapabilities(
        vector_search=True,
        temporal_validity=True,
        persistence=True,
        notes="Mem0 hosted (MEM0_API_KEY) or local SDK; requires memoryaudit[mem0].",
    )


@register_adapter
class ZepAdapter(_VendorBridge):
    name = "zep"
    backend = "zep"
    capabilities = AdapterCapabilities(
        graph_traversal=True,
        temporal_validity=True,
        persistence=True,
        notes="Zep Community Edition via zep-python; requires a local server.",
    )


@register_adapter
class LettaAdapter(_VendorBridge):
    name = "letta"
    backend = "letta"
    capabilities = AdapterCapabilities(
        vector_search=True,
        persistence=True,
        notes="Letta archival memory; requires LETTA_AGENT_ID and a running server.",
    )

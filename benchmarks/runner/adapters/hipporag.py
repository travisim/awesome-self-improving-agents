"""HippoRAG adapter stub.

HippoRAG is an offline corpus index plus a Personalized-PageRank retrieval
pipeline, not a store/retrieve/update/reset memory backend. This stub exists so
the integration boundary is explicit and documented; it is deliberately **not**
registered, so `--list-adapters` never advertises a broken adapter.

See `docs/hipporag.md` for the paper summary and the mismatch.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .base import AdapterCapabilities, MemoryAdapter


class HippoRAGAdapter(MemoryAdapter):
    name = "hipporag-stub"
    capabilities = AdapterCapabilities(
        graph_traversal=True,
        persistence=True,
        notes=(
            "Stub only: HippoRAG is an offline corpus index/PPR retrieval pipeline, "
            "not a per-key memory backend. See docs/hipporag.md."
        ),
    )

    def __init__(self) -> None:
        raise RuntimeError(
            "HippoRAGAdapter is a stub. HippoRAG is an offline corpus index and "
            "Personalized PageRank retrieval pipeline, not a per-key memory store. "
            "Use a separate retrieval harness; see docs/hipporag.md."
        )

    def store(self, key: str, value: str, metadata: Optional[Dict[str, str]] = None) -> None:
        raise NotImplementedError("see docs/hipporag.md")

    def retrieve(self, query: str, limit: int = 5) -> List[str]:
        raise NotImplementedError("see docs/hipporag.md")

    def update(self, key: str, new_value: str) -> None:
        raise NotImplementedError("see docs/hipporag.md")

    def reset(self) -> None:
        raise NotImplementedError("see docs/hipporag.md")

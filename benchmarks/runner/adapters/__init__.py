"""Memory backend adapters for the self-improvement benchmark suite.

Importing this package exposes `MemoryAdapter` and the registry helpers. Concrete
backends live in sibling modules and register themselves with `@register_adapter`.
"""

from . import vendor  # noqa: F401 - registers the real backend adapters
from .base import (
    AdapterCapabilities,
    MemoryAdapter,
    available_adapters,
    register_adapter,
)

__all__ = [
    "AdapterCapabilities",
    "MemoryAdapter",
    "available_adapters",
    "register_adapter",
]

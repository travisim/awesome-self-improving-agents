"""Memory backends an audit can run against.

The built-in :class:`KeywordMemoryAdapter` is dependency-free and exists so the
audit works out of the box. The vendor adapters are *real* wrappers: they import
the vendor SDK lazily, take credentials from the environment, and raise a clear
error when the SDK or configuration is missing. Nothing here calls a model or
fabricates data; the adapter only stores and retrieves what you put in it.

Configuration (never commit secrets; use a local ``.env`` or your shell):

* Mem0 — ``MEM0_API_KEY`` for the hosted free tier, or ``MEM0_CONFIG`` pointing
  at a local Mem0 config file. ``MEM0_USER_ID`` names the memory namespace.
* Zep — ``ZEP_API_KEY`` and ``ZEP_API_URL`` for Zep Community Edition, or the
  cloud SDK's credentials. ``ZEP_SESSION_ID`` names the session.
* Letta — ``LETTA_API_KEY``/``LETTA_BASE_URL`` and ``LETTA_AGENT_ID``. The agent
  must already exist; archival memory is scoped to that agent.

The adapters expose the same four operations the audit needs: ``store``,
``retrieve``, ``update`` and ``reset``. They are deliberately small so a
conformance test can run against a local instance or be skipped when unavailable.
"""

from __future__ import annotations

import contextlib
import os
import re
from typing import Any, Dict, List, Optional, Protocol, Tuple

_WORD = re.compile(r"[a-z0-9_]+")


def _tokens(text: str) -> List[str]:
    return _WORD.findall((text or "").lower())


def _rank(values: List[str], query: str, limit: int) -> List[str]:
    """Deduplicate and rank stored values by keyword overlap, newest wins ties."""
    wanted = set(_tokens(query))
    seen = set()
    unique: List[Tuple[int, str]] = []
    for index, value in enumerate(values):
        if not value or value in seen:
            continue
        seen.add(value)
        unique.append((index, value))
    scored = [
        (len(wanted & set(_tokens(value))), -index, value)
        for index, value in unique
    ]
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [value for _score, _index, value in scored[:limit]]


def _as_text(item: Any, *keys: str) -> str:
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        for key in keys:
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value
        return ""
    for key in keys:
        value = getattr(item, key, None)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def _items(result: Any) -> List[Any]:
    if result is None:
        return []
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        for key in ("results", "memories", "data", "items"):
            value = result.get(key)
            if isinstance(value, list):
                return value
        return [result]
    for key in ("results", "memories", "data", "items"):
        value = getattr(result, key, None)
        if isinstance(value, list):
            return value
    return [result]


class MemoryAdapter(Protocol):
    """Structural interface implemented by every backend below."""

    name: str

    def store(self, key: str, value: str, metadata: Optional[Dict[str, str]] = None) -> None:
        ...

    def retrieve(self, query: str, limit: int = 5) -> List[str]:
        ...

    def update(self, key: str, new_value: str) -> None:
        ...

    def reset(self) -> None:
        ...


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


class _LastWriteWinsMixin:
    """Track key -> value so backends without a per-item update can rebuild."""

    def _init_shadow(self) -> None:
        self._shadow: Dict[str, str] = {}
        self._order: List[str] = []

    def _record(self, key: str, value: str) -> None:
        if key not in self._shadow:
            self._order.append(key)
        self._shadow[key] = value

    def _forget(self, key: str) -> None:
        self._shadow.pop(key, None)
        if key in self._order:
            self._order.remove(key)

    def _values(self) -> List[str]:
        return [self._shadow[key] for key in self._order if key in self._shadow]


class Mem0Adapter:
    """Mem0 wrapper. Uses the hosted client with an API key, else the local SDK.

    ``MemoryClient`` (cloud) and ``Memory`` (open source) expose the same
    add/search/update/delete_all surface in current releases. The adapter maps a
    stable key to the memory id Mem0 returns so ``update`` is a real replacement
    rather than a second, contradictory memory.
    """

    name = "mem0"

    def __init__(
        self,
        api_key: Optional[str] = None,
        user_id: Optional[str] = None,
        config_path: Optional[str] = None,
    ) -> None:
        try:
            from mem0 import Memory, MemoryClient
        except ImportError as exc:  # pragma: no cover - depends on the environment
            raise RuntimeError(
                "Mem0Adapter requires the Mem0 SDK: pip install 'memoryaudit[mem0]' "
                "(mem0ai needs Python 3.10+)."
            ) from exc

        self.user_id = user_id or os.environ.get("MEM0_USER_ID", "memoryaudit")
        self._ids: Dict[str, Optional[str]] = {}
        key = api_key or os.environ.get("MEM0_API_KEY")
        config = config_path or os.environ.get("MEM0_CONFIG")
        try:
            if key:
                self._client = MemoryClient(api_key=key)
                self.mode = "cloud"
            elif config:
                self._client = Memory.from_config_file(config)
                self.mode = "local-config"
            else:
                self._client = Memory()
                self.mode = "local"
        except Exception as exc:  # configuration or credential failure at startup
            raise RuntimeError(
                "could not initialize Mem0. Set MEM0_API_KEY for the hosted API or "
                "MEM0_CONFIG to a local Mem0 configuration file."
            ) from exc

    def store(self, key: str, value: str, metadata: Optional[Dict[str, str]] = None) -> None:
        payload = dict(metadata or {})
        payload["memoryaudit_key"] = key
        result = self._client.add(value, user_id=self.user_id, metadata=payload)
        items = _items(result)
        memory_id = None
        if items:
            first = items[0]
            memory_id = first.get("id") if isinstance(first, dict) else getattr(first, "id", None)
        self._ids[key] = memory_id

    def retrieve(self, query: str, limit: int = 5) -> List[str]:
        try:
            result = self._client.search(query, user_id=self.user_id, limit=limit)
        except TypeError:  # older releases used filters={...}
            result = self._client.search(query, filters={"user_id": self.user_id}, limit=limit)
        values = [_as_text(item, "memory", "text", "content") for item in _items(result)]
        return [value for value in values if value][:limit]

    def update(self, key: str, new_value: str) -> None:
        memory_id = self._ids.get(key)
        if not memory_id:
            self.store(key, new_value)
            return
        try:
            self._client.update(memory_id, data=new_value)
        except TypeError:  # older releases used text=
            self._client.update(memory_id, text=new_value)

    def reset(self) -> None:
        try:
            self._client.delete_all(user_id=self.user_id)
        except TypeError:
            self._client.delete_all(self.user_id)
        self._ids.clear()


class ZepAdapter(_LastWriteWinsMixin):
    """Zep Community Edition wrapper built on ``zep-python`` (the OSS SDK).

    Zep's session memory has no per-message update call, so ``update`` rebuilds
    the session from the adapter's write log. That is deliberate: appending a
    second fact would leave the stale one retrievable, which is the exact defect
    COF measures. Values are read back from Zep and ranked locally because the
    OSS SDK returns recent memory, not an arbitrary semantic-search endpoint.
    """

    name = "zep"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> None:
        try:
            from zep_python import Message
            from zep_python.client import Zep
        except ImportError as exc:  # pragma: no cover - depends on the environment
            raise RuntimeError(
                "ZepAdapter requires the Zep OSS SDK: pip install 'memoryaudit[zep]' "
                "(zep-python). For Zep Cloud v4 use its thread API directly."
            ) from exc

        self._message_cls = Message
        self.session_id = session_id or os.environ.get("ZEP_SESSION_ID", "memoryaudit")
        self._init_shadow()
        self._client = Zep(
            api_key=api_key or os.environ.get("ZEP_API_KEY"),
            base_url=base_url or os.environ.get("ZEP_API_URL") or "http://localhost:8000",
        )
        self._ensure_session()

    def _ensure_session(self) -> None:
        # The session may already exist; a real connection failure surfaces on
        # the first store/retrieve call with the SDK's own error.
        with contextlib.suppress(Exception):
            self._client.memory.add_session(
                session_id=self.session_id, user_id="memoryaudit"
            )

    def _rebuild(self) -> None:
        with contextlib.suppress(Exception):
            self._client.memory.delete(self.session_id)
        self._ensure_session()
        for value in self._values():
            self._client.memory.add(
                self.session_id,
                messages=[self._message_cls(role="user", content=value)],
            )

    def store(self, key: str, value: str, metadata: Optional[Dict[str, str]] = None) -> None:
        if key in self._shadow:
            self._record(key, value)
            self._rebuild()
            return
        self._record(key, value)
        payload = dict(metadata or {})
        payload["memoryaudit_key"] = key
        message = self._message_cls(role="user", content=value, metadata=payload)
        self._client.memory.add(self.session_id, messages=[message])

    def retrieve(self, query: str, limit: int = 5) -> List[str]:
        memory = self._client.memory.get(self.session_id, lastn=max(limit * 4, 20))
        values = [str(fact) for fact in getattr(memory, "facts", None) or []]
        values.extend(
            _as_text(fact, "fact", "content", "text")
            for fact in getattr(memory, "relevant_facts", None) or []
        )
        summary = getattr(memory, "summary", None)
        if summary is not None:
            values.append(_as_text(summary, "summary", "content", "text"))
        values.extend(
            _as_text(message, "content", "text")
            for message in getattr(memory, "messages", None) or []
        )
        return _rank(values, query, limit)

    def update(self, key: str, new_value: str) -> None:
        self._record(key, new_value)
        self._rebuild()

    def reset(self) -> None:
        with contextlib.suppress(Exception):
            self._client.memory.delete(self.session_id)
        self._shadow.clear()
        self._order.clear()
        self._ensure_session()


class LettaAdapter(_LastWriteWinsMixin):
    """Letta archival-memory wrapper.

    Modern ``letta-client`` exposes ``client.agents.passages``; the older
    ``letta`` package exposed ``get_archival_memory``/``insert_archival_memory``.
    Both are supported. The agent must already exist and be identified by
    ``LETTA_AGENT_ID``; creating an agent requires an LLM configuration and is
    intentionally left to the operator.
    """

    name = "letta"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        agent_id: Optional[str] = None,
        environment: Optional[str] = None,
    ) -> None:
        self.agent_id = agent_id or os.environ.get("LETTA_AGENT_ID")
        if not self.agent_id:
            raise RuntimeError(
                "LettaAdapter needs LETTA_AGENT_ID (an existing Letta agent). "
                "Create one with the Letta CLI/UI first; the audit never creates "
                "agents or model configurations for you."
            )
        self._init_shadow()
        self._ids: Dict[str, Optional[str]] = {}
        self._modern = True
        try:
            from letta_client import Letta
        except ImportError:
            try:
                from letta import create_client
            except ImportError as exc:  # pragma: no cover - depends on the environment
                raise RuntimeError(
                    "LettaAdapter requires letta-client (or the legacy letta package): "
                    "pip install 'memoryaudit[letta]'."
                ) from exc
            self._client = create_client()
            self._modern = False
        else:
            kwargs: Dict[str, Any] = {}
            key = api_key or os.environ.get("LETTA_API_KEY")
            url = base_url or os.environ.get("LETTA_BASE_URL")
            env = environment or os.environ.get("LETTA_ENVIRONMENT")
            if key:
                kwargs["api_key"] = key
            if url:
                kwargs["base_url"] = url
            elif env:
                kwargs["environment"] = env
            self._client = Letta(**kwargs)

    def _create_passage(self, key: str, value: str) -> Optional[str]:
        tag = f"memoryaudit:{key}"
        if self._modern:
            created = self._client.agents.passages.create(
                agent_id=self.agent_id, text=value, tags=[tag]
            )
            items = _items(created)
            first = items[0] if items else None
            return first.get("id") if isinstance(first, dict) else getattr(first, "id", None)
        created = self._client.insert_archival_memory(self.agent_id, value)
        return getattr(created, "id", None) if not isinstance(created, dict) else created.get("id")

    def store(self, key: str, value: str, metadata: Optional[Dict[str, str]] = None) -> None:
        memory_id = self._create_passage(key, value)
        self._ids[key] = memory_id
        self._record(key, value)

    def retrieve(self, query: str, limit: int = 5) -> List[str]:
        if self._modern:
            response = self._client.agents.passages.search(
                agent_id=self.agent_id, query=query, top_k=limit
            )
            results = _items(response)
            values = [_as_text(item, "content", "text") for item in results]
            if any(values):
                return [value for value in values if value][:limit]
            passages = self._client.agents.passages.list(
                agent_id=self.agent_id, search=query, limit=limit
            )
            return [
                value
                for value in (_as_text(item, "text", "content") for item in _items(passages))
                if value
            ][:limit]
        passages = self._client.get_archival_memory(self.agent_id)
        values = [_as_text(item, "text", "content", "memory") for item in _items(passages)]
        return _rank([value for value in values if value], query, limit)

    def update(self, key: str, new_value: str) -> None:
        memory_id = self._ids.get(key)
        if memory_id:
            if self._modern:
                self._client.agents.passages.delete(memory_id, agent_id=self.agent_id)
            else:
                self._client.delete_archival_memory(self.agent_id, memory_id)
        self.store(key, new_value)

    def reset(self) -> None:
        if self._modern:
            while True:
                passages = _items(
                    self._client.agents.passages.list(agent_id=self.agent_id, limit=100)
                )
                if not passages:
                    break
                deleted = 0
                for passage in passages:
                    memory_id = passage.get("id") if isinstance(passage, dict) else getattr(passage, "id", None)
                    if memory_id:
                        self._client.agents.passages.delete(memory_id, agent_id=self.agent_id)
                        deleted += 1
                if len(passages) < 100 or deleted == 0:
                    break
        else:
            for passage in _items(self._client.get_archival_memory(self.agent_id)):
                memory_id = passage.get("id") if isinstance(passage, dict) else getattr(passage, "id", None)
                if memory_id:
                    self._client.delete_archival_memory(self.agent_id, memory_id)
        self._ids.clear()
        self._shadow.clear()
        self._order.clear()


_BACKENDS = {
    "keyword": KeywordMemoryAdapter,
    "baseline": KeywordMemoryAdapter,
    "mem0": Mem0Adapter,
    "zep": ZepAdapter,
    "letta": LettaAdapter,
}


def build_adapter(name: str, **kwargs: Any) -> MemoryAdapter:
    """Build a backend by name: ``keyword``, ``mem0``, ``zep`` or ``letta``."""
    key = (name or "").strip().lower()
    if key not in _BACKENDS:
        raise ValueError(
            f"unknown memory backend {name!r} (expected keyword, mem0, zep or letta)"
        )
    return _BACKENDS[key](**kwargs)


def available_backends() -> List[str]:
    return ["keyword", "mem0", "zep", "letta"]

"""Agents under test.

An agent is anything that can observe context, start a new session, answer a
question, and be cleared. Two implementations ship here:

* ``MemoryBackedAgent`` wraps a memory adapter and answers with the retrieved
  memories. It is a *retrieval baseline*, not a model: a low score means the
  backend failed to surface the right memory, not that a language model failed.
* ``CommandAgent`` shells out to any program that reads a prompt on stdin and
  writes an answer to stdout. This is how you audit Claude Code, Cursor, a local
  model, or your own agent without the audit needing API keys.
"""

from __future__ import annotations

import shlex
import subprocess
from typing import List, Optional, Protocol

from .adapters import KeywordMemoryAdapter, MemoryAdapter, build_adapter


class Agent(Protocol):
    name: str

    def clear(self) -> None:
        """Forget everything, including long-term memory."""

    def new_session(self) -> None:
        """Start a fresh session but keep long-term memory."""

    def observe(self, content: str) -> None:
        """Feed context the agent should remember."""

    def answer(self, question: str) -> str:
        """Answer using whatever it remembers."""


class MemoryBackedAgent:
    def __init__(
        self,
        adapter: Optional[MemoryAdapter] = None,
        name: Optional[str] = None,
    ) -> None:
        self.adapter = adapter or KeywordMemoryAdapter()
        self.name = name or "baseline:{}".format(getattr(self.adapter, "name", "adapter"))
        self._turn = 0

    def clear(self) -> None:
        self.adapter.reset()
        self._turn = 0

    def new_session(self) -> None:
        self._turn = 0

    def observe(self, content: str) -> None:
        self._turn += 1
        self.adapter.store(f"turn-{self._turn}", content, {"turn": str(self._turn)})

    def answer(self, question: str) -> str:
        hits = self.adapter.retrieve(question, limit=5)
        return "\n".join(hits) if hits else ""


class CommandAgent:
    """Run an external command per question.

    The command receives the observed context and the question on stdin as:

        <context lines>

        Q: <question>
        A:

    and must print only the answer on stdout.
    """

    def __init__(self, command: str, timeout: float = 120.0) -> None:
        self.command = shlex.split(command)
        if not self.command:
            raise ValueError("empty agent command")
        if timeout <= 0:
            raise ValueError("agent timeout must be positive")
        self.timeout = timeout
        self.name = f"command:{command}"
        self._context: List[str] = []

    def clear(self) -> None:
        self._context = []

    def new_session(self) -> None:
        self._context = []

    def observe(self, content: str) -> None:
        self._context.append(content)

    def answer(self, question: str) -> str:
        prompt = "\n".join([*self._context, f"Q: {question}", "A:"])
        completed = subprocess.run(
            self.command,
            input=prompt,
            capture_output=True,
            text=True,
            timeout=self.timeout,
        )
        if completed.returncode != 0:
            stderr = (completed.stderr or "").strip()[:300]
            raise RuntimeError(
                f"agent command failed with exit {completed.returncode}: {stderr}"
            )
        return (completed.stdout or "").strip()


def build_agent(spec: str, timeout: float = 120.0) -> Agent:
    """Build an agent from a CLI spec.

    Supported specs:
    * ``baseline`` / ``keyword`` — the dependency-free retrieval reference.
    * ``memory:<backend>`` — baseline retrieval backed by Mem0, Zep or Letta.
    * ``command:<shell command>`` — any program that reads stdin and writes stdout.
    """
    if timeout <= 0:
        raise ValueError("agent timeout must be positive")
    spec = spec.strip()
    if spec in ("baseline", "keyword", ""):
        return MemoryBackedAgent()
    if spec.startswith("memory:"):
        backend = spec[len("memory:") :].strip()
        if not backend:
            raise ValueError("memory:<backend> needs a backend name (mem0, zep or letta)")
        adapter = build_adapter(backend)
        return MemoryBackedAgent(adapter, name=f"memory:{backend.lower()}")
    if spec.startswith("command:"):
        command = spec[len("command:") :].strip()
        if not command:
            raise ValueError("command:<shell command> needs a command")
        return CommandAgent(command, timeout=timeout)
    raise ValueError(
        f"unknown agent spec {spec!r} (expected 'baseline', "
        "'memory:<mem0|zep|letta>' or 'command:<cmd>')"
    )

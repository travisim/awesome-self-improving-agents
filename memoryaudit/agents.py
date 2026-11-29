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

from .adapters import KeywordMemoryAdapter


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
    def __init__(self, adapter: Optional[KeywordMemoryAdapter] = None) -> None:
        self.adapter = adapter or KeywordMemoryAdapter()
        self.name = "baseline:%s" % getattr(self.adapter, "name", "adapter")
        self._turn = 0

    def clear(self) -> None:
        self.adapter.reset()
        self._turn = 0

    def new_session(self) -> None:
        self._turn = 0

    def observe(self, content: str) -> None:
        self._turn += 1
        self.adapter.store("turn-%d" % self._turn, content, {"turn": str(self._turn)})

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

    def __init__(self, command: str, timeout: int = 120) -> None:
        self.command = shlex.split(command)
        if not self.command:
            raise ValueError("empty agent command")
        self.timeout = timeout
        self.name = "command:%s" % command
        self._context: List[str] = []

    def clear(self) -> None:
        self._context = []

    def new_session(self) -> None:
        self._context = []

    def observe(self, content: str) -> None:
        self._context.append(content)

    def answer(self, question: str) -> str:
        prompt = "\n".join(self._context + ["Q: %s" % question, "A:"])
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
                "agent command failed with exit %d: %s" % (completed.returncode, stderr)
            )
        return (completed.stdout or "").strip()


def build_agent(spec: str) -> Agent:
    """Build an agent from a CLI spec: ``baseline`` or ``command:<shell command>``."""
    spec = spec.strip()
    if spec in ("baseline", "keyword", ""):
        return MemoryBackedAgent()
    if spec.startswith("command:"):
        return CommandAgent(spec[len("command:") :])
    raise ValueError(
        "unknown agent spec %r (expected 'baseline' or 'command:<cmd>')" % spec
    )

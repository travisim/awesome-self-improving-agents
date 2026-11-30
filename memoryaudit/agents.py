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

import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path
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

    def __init__(
        self,
        command: str,
        timeout: float = 120.0,
        cwd: Optional[str] = None,
    ) -> None:
        self.command = shlex.split(command)
        if not self.command:
            raise ValueError("empty agent command")
        if timeout <= 0:
            raise ValueError("agent timeout must be positive")
        self.timeout = timeout
        self.name = f"command:{command}"
        self._context: List[str] = []
        self._sandbox: Optional[str] = None

        # Command agents must not be able to read the benchmark dataset from
        # the repository working tree. By default, run them in a fresh temporary
        # directory with an empty git repo (some CLIs require one). Callers who
        # need repository context can opt in with ``cwd``/``--agent-cwd``.
        if cwd is None:
            self._sandbox = tempfile.mkdtemp(prefix="memoryaudit-agent-")
            self.cwd = self._sandbox
            subprocess.run(
                ["git", "init", "-q"],
                cwd=self.cwd,
                capture_output=True,
                text=True,
                check=False,
            )
        else:
            path = Path(cwd).expanduser().resolve()
            if not path.is_dir():
                raise ValueError(f"agent cwd is not a directory: {path}")
            self.cwd = str(path)

        # Resolve a relative executable path before changing cwd, so
        # ``command:examples/agents/foo.sh`` still works from the sandbox.
        executable = self.command[0]
        if "/" in executable and not os.path.isabs(executable):
            self.command[0] = str((Path.cwd() / executable).resolve())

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
            cwd=self.cwd,
        )
        if completed.returncode != 0:
            stderr = (completed.stderr or "").strip()[:300]
            raise RuntimeError(
                f"agent command failed with exit {completed.returncode}: {stderr}"
            )
        return (completed.stdout or "").strip()

    def close(self) -> None:
        if self._sandbox is not None:
            shutil.rmtree(self._sandbox, ignore_errors=True)
            self._sandbox = None


def build_agent(
    spec: str,
    timeout: float = 120.0,
    agent_cwd: Optional[str] = None,
) -> Agent:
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
        return CommandAgent(command, timeout=timeout, cwd=agent_cwd)
    raise ValueError(
        f"unknown agent spec {spec!r} (expected 'baseline', "
        "'memory:<mem0|zep|letta>' or 'command:<cmd>')"
    )

# Wiring MemoryAudit to real agents

A command agent is any program that reads the prompt on stdin and prints only
the answer on stdout. The scripts here are thin wrappers around CLIs you already
use.

| Wrapper | Requires | Notes |
| :--- | :--- | :--- |
| `claude-code.sh` | Claude Code (`claude`) | Uses `-p/--print`, non-interactive |
| `codex.sh` | Codex CLI (`codex`) | Uses `codex exec -` (stdin); run inside a git repo |
| `llm.sh` | `llm` (`pip install llm`) | Generic model call |

## Usage

```bash
chmod +x examples/agents/claude-code.sh
memoryaudit run --agent "command:examples/agents/claude-code.sh" --limit 3
```

Drop `--limit` for the full 25 cases. Add `--filler` while testing NIMS: it fills
each session to `total_turns`, which makes the command agent read a realistic
context instead of a single needle. `--agent-timeout` caps each call (default
120s); `--fail-fast` stops after the first failure.

## Two things to expect

1. **Cost.** One model call per case (25 total). Start with `--limit`.
2. **Statelessness.** A one-shot CLI has no memory between invocations, so
   **CSST will fail** — the skill taught in session 1 cannot survive into
   session 2. That is a true finding about the setup, not a defect in the audit.
   To pass CSST, the agent you wrap must actually persist memory (for Claude
   Code, that means resuming a session or using a memory plugin).

## Writing your own wrapper

Any executable works. It must:

- read the whole prompt from stdin,
- print **only** the answer to stdout (no logs, no banners),
- exit non-zero on failure.

A minimal wrapper in Python:

```python
import sys
prompt = sys.stdin.read()
print(my_agent(prompt))
```

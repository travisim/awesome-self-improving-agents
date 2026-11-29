#!/usr/bin/env bash
# Audit Codex in non-interactive exec mode.
#
#   chmod +x examples/agents/codex.sh
#   memoryaudit run --agent "command:examples/agents/codex.sh" --limit 3
#
# `codex exec -` reads the prompt from stdin. Run it inside a git repository:
# Codex may refuse to operate outside one.
set -euo pipefail
exec codex exec -

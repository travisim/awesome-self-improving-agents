#!/usr/bin/env bash
# Audit the `llm` CLI (pip install llm). Optional: requires `llm` on PATH.
#
#   chmod +x examples/agents/llm.sh
#   memoryaudit run --agent "command:examples/agents/llm.sh" --limit 3
set -euo pipefail
exec llm "$(cat)"

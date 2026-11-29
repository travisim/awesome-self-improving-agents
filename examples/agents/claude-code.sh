#!/usr/bin/env bash
# Audit Claude Code in non-interactive print mode.
#
#   chmod +x examples/agents/claude-code.sh
#   memoryaudit run --agent "command:examples/agents/claude-code.sh" --limit 3
#
# Each case is one model call. Use --limit while experimenting.
# Claude Code is stateless across separate -p invocations unless you resume a
# session, so expect CSST (cross-session transfer) to fail. That is a finding
# about the setup, not a bug in the audit.
set -euo pipefail
prompt="$(cat)"
exec claude -p "$prompt"

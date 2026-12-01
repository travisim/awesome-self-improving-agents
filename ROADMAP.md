# Roadmap

v0.1.0 shipped a working MemoryAudit: 15 scenarios, two agent modes, reproducible
JSON + SVG reports, 21 tests at the time, clean ruff, CI green.

Nothing below is claimed as done. Each task lists its acceptance criterion so a
contributor knows when it is finished.

Status snapshot: 2026-12-02. `v0.1.0` is tagged; `v0.2.0` is in this tree but is
not on PyPI yet (trusted publishing needs the repository owner).

## v0.2 — "installable and credible" (target: 2 weeks)

### Release engineering
- [ ] Publish `memoryaudit` to PyPI (trusted publishing via `.github/workflows/publish.yml`).
      Done when `pip install memoryaudit && memoryaudit selftest` works on a clean machine.
      **Blocked:** no PyPI token/trusted publisher is configured for this machine
      (the repository has no `pypi` environment yet). v0.3.0 is the latest public
      GitHub release with sdist/wheel; the publish workflow is gated by `PYPI_READY` so
      release events skip instead of failing. Set `PYPI_READY=true` after the
      trusted publisher exists.
- [x] Publish v0.3.0 as the latest public GitHub release with sdist/wheel, a
      direct wheel install URL, and a zero-install `uvx` path.
- [x] CI matrix: Python 3.9, 3.10, 3.11, 3.12, 3.13 + `ruff check` + `uv build`.
      Every job is green on main (Validate run 46444086264): datasets, all five
      Python versions, ruff, and the build/install job. The 3.9 job uses
      uv-managed CPython because the current Ubuntu image no longer provides it.
- [x] Add `twine check` to the publish workflow (and to the build job).
- [x] Tag `v0.1.0` and attach the sdist/wheel. The tag is pushed; the release is a
      draft so publishing does not fail before PyPI is configured. The v0.2.0
      artifacts are attached to a second draft release.

### Benchmark quality
- [x] **NIMS filler turns.** `--filler` generates deterministic noise up to
      `total_turns`, placing the needle at `injected_turn`. Same `--seed` produces
      the same run; this is enforced by `test_filler_run_is_reproducible`.
- [x] Enforce benchmark validity: 15/15 COF traps and expecteds verbatim, 5/5
      NIMS expected values in needles, 3/3 CSST commands in teaching, and an
      echoing agent scores 0/15 COF (validator + tests enforce it).
- [x] Expand COF from 7 to 15 cases: numeric updates, renamed entities, reversed
      instructions, and a prefix case (`v1.2` / `v1.2.7`, alongside the `npm` / `pnpm`
      class). COF now strips expected occurrences before checking for the stale trap.
- [x] Add a VSCE dataset (iterations-to-convergence + degenerate-reflection rate),
      issue #7. Dataset, schema validation, offline verifier, and source-checkout
      convergence harness (`--metric VSCE`) ship.
- [x] Add NIMS cases at 25 and 75 turns (7 NIMS cases total).
- [x] Add `--json` output to the dataset validator (`eval_memory.py --validate --json`).
- [x] Document the scoring contract in `benchmarks/README.md` with a worked
      example, issue #8. Also added `docs/methodology.md`.

### Adapters
- [~] Real `MemoryAdapter` implementations for Mem0, Zep and Letta behind the
      existing interface, each with a conformance test that runs offline or is
      skipped.
      Implemented in `memoryaudit/adapters.py` and registered in
      `benchmarks/runner/adapters/vendor.py`; offline interface tests and skipped
      live CRUD tests exist. **Not met:** `memoryaudit run --agent memory:mem0`
      cannot produce a report with no network unless the Mem0 SDK and a local
      model/embedder are installed. CI skips the live test; it does not fake it.

### Agent ergonomics
- [x] `--agent-timeout` flag (was hardcoded to 120s per question).
- [x] `--fail-fast` for debugging a broken agent (partial report, exit 1).
- [x] `memoryaudit report --input report.json` to re-render an existing report.
- [x] Streaming/progress output for slow command agents (per-case lines on stderr;
      `--quiet` suppresses them).

## v0.3 — "trusted"

- [ ] Five published, reproducible runs against real memory setups, each linking
      its config and logs.
- [x] Methodology page with the exact pass rules and known false-positive classes
      (`docs/methodology.md`).
- [ ] Public leaderboard where every entry links its config + dataset hashes.
- [ ] Badge adoption by at least one external memory project (opt-in; never open a
      badge PR on someone else's repo unprompted).
- [~] `examples/agents/*.sh` verified against current CLI versions. `bash -n`
      passes; the `claude -p` and `codex exec -` stdin contracts were checked
      against Claude Code 2.1.332 and codex-cli 0.172.0. The `llm` CLI is not
      installed and no live model call was made, so end-to-end behaviour remains
      unverified.

## Distribution backlog

- [ ] Publish the comparison post ("five tools, same 15 scenarios").
- [ ] Show HN, r/ClaudeAI, r/LocalLLaMA, r/MachineLearning.
- [ ] Submit to MCP directories and relevant awesome lists.
- [ ] Offer scorecards privately to each project; let them choose to display it.

## Non-goals

- Hosting other people's memory.
- Shipping a "leaderboard" of numbers we did not compute.
- Ranking models; MemoryAudit measures behaviour against fixed scenarios, not quality.

## How to verify the current state

```bash
python3 -m unittest discover -s tests -t .   # 70 tests, 3 live-backend tests skipped
uvx ruff@latest check .                       # clean
python3 tools/sync_datasets.py --check        # packaged data matches canonical
python3 -m memoryaudit selftest               # 25 cases
python3 benchmarks/runner/eval_memory.py --validate  # 30 scenarios incl. VSCE dataset
uv build && uvx twine@latest check dist/*
```

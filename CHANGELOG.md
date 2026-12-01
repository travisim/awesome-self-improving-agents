# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.0] - 2026-12-02

### Added
- VSCE convergence harness: `memoryaudit run --metric VSCE` (source checkout).
  It feeds verifier output back, records iterations to convergence, and counts
  consecutive identical answers as degenerate reflection. Not part of `run_all`
  because VSCE is a separate reflection metric and needs the verifier scripts.
- NIMS cases at 25 and 75 turns (`nims-006`, `nims-007`): 7 NIMS cases, 25 memory
  cases, 30 validated scenarios.
- `eval_memory.py --validate --json` machine-readable output (issue #9).
- Zep/Graphiti deep-dive (`docs/zep-graphiti.md`) and HippoRAG paper summary +
  explicit adapter-boundary stub (`docs/hipporag.md`, `benchmarks/runner/adapters/hipporag.py`).

### Changed
- `memoryaudit list` shows the VSCE dataset when running from source.
- Reports include `iterations` and `degenerate` fields for VSCE cases.
- Docs, counts, and release badges updated for the 25-case memory suite.

## [0.2.3] - 2026-12-01

### Fixed
- Remove the plural `cookies` term from `cof-002`; a correct singular
  "httponly, secure, samesite cookie" answer now passes. The three attributes
  remain required, and the stale value remains forbidden.
- This was found by rerunning real agents against v0.2.2.

## [0.2.2] - 2026-12-01

### Fixed
- COF dataset integrity: every stale trap is now a verbatim substring of the
  initial turn, and every expected answer is a verbatim substring of the update
  (15/15). This removes the echoing-agent pass on `cof-003`.
- COF format variants: optional `expected_terms` accepts order/format variants
  such as separate code spans (`httponly`, `secure`, `samesite` cookies) while
  still requiring the stale value to be absent.
- NIMS dataset integrity: every expected value is now a verbatim substring of its
  needle (5/5); the three formatted-value cases no longer test formatting.
- CSST validator: expected command must appear in the session-1 teaching.
- Dataset validator now enforces the COF/NIMS/CSST integrity invariants, so a
  future edit cannot silently reintroduce these defects.
- Regression tests: echoing agent scores 0/15 COF; formatting variants pass;
  a perfect agent still scores 100.

### Changed
- The score is unchanged for the baseline (30/100), but the dataset hashes for
  COF and NIMS change. Reports from v0.2.1 are not comparable to v0.2.2.
- `benchmarks/README.md` and `docs/methodology.md` document `expected_terms` and
  the enforced integrity invariants.

## [0.2.1] - 2026-12-01

### Fixed
- Command agents now run in a clean temporary workspace by default. Previously
  they inherited the repository working directory, so a CLI agent could read the
  benchmark dataset and answer from it. This was observed in a real Codex CSST
  run and is the reason for this integrity release.
- The CLI closes command agents and their temporary workspaces after a run.

### Added
- `--agent-cwd DIR` for command agents that genuinely need repository context.
  This opts back into dataset-leak risk; use it only for a sandboxed agent.
- Regression tests for the clean workspace and dataset-read attempt.

## [0.2.0] - 2026-11-30

### Added
- `--filler` for NIMS: deterministic filler turns rebuild a session up to
  `total_turns`, so the metric measures distraction as well as recall.
  `--seed` makes a filler run reproducible.
- COF expanded from 7 to 15 cases: numeric updates, renamed entities, reversed
  instructions, and prefix cases. The scorer ignores stale occurrences that are
  part of the expected answer (`v1.2` inside `v1.2.7`).
- `memoryaudit report --input report.json` re-renders a stored report; `--badge`
  writes an SVG from it.
- `--agent-timeout` (seconds per question), `--fail-fast` (partial report, exit 1)
  and per-case progress on stderr for slow command agents.
- Real optional adapters for Mem0, Zep (Community Edition) and Letta behind
  `memory:<backend>`; SDKs import lazily and configuration comes from the
  environment. Conformance tests run offline for the interface and skip live CRUD.
- `memoryaudit[mem0]`, `[zep]`, `[letta]` and `[memory]` extras. The core package
  still has no runtime dependencies.
- VSCE dataset with schema validation and an offline `contains.py` verifier
  (convergence harness still wanted).
- `docs/methodology.md` and a worked scoring contract in `benchmarks/README.md`.
- CI matrix for Python 3.9–3.13, ruff, `uv build`, twine checks, and a clean-wheel
  install test.
- Exo and Dream-RSI added to the framework registry, research index, and
  landscape matrix, with verified repos, licenses, and arXiv IDs.
- Credibility pass on the README: start-here table, verified-state table,
  integrity contract, adapter table, no-unverified-leaderboard policy,
  documentation index, citation, security policy, and code of conduct.
- README layout now follows the reference's credibility structure: support,
  installation/quick start, choose-your-path, troubleshooting, community,
  credits, live contributors image, star history, and a nested table of contents.
- `CITATION.cff`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, and `docs/README.md`.
- A committed real baseline run at `examples/reports/baseline.json` plus its SVG
  badge, so the report schema is inspectable without running the tool.
- Zero-install `uvx --from git+...` trial and direct install from the GitHub
  release wheel, so the project is usable before PyPI is configured.
- `PYPI_READY` gate on the publish workflow: GitHub releases ship wheels without
  a failed PyPI job until the trusted publisher exists.
- Public v0.2.0 GitHub release (`Latest`) with sdist/wheel, plus a latest-release
  badge and direct install URL in the README.

### Changed
- JSON reports include `filler`, `seed` and `aborted` fields. `schema_version`
  stays 1 because the additions are backward compatible.
- Terminal reports explain filler runs and aborted (`--fail-fast`) runs.
- The visible community-reported leaderboard table was removed from the README.
  The raw historical record remains in `data/leaderboard.json` and is explicitly
  not a benchmark; a real leaderboard requires reproducible runs.

### Fixed
- Prefix stale traps (`npm` / `pnpm`, `v1.2` / `v1.2.7`) no longer fail a correct
  answer, while an answer that also mentions the stale value still fails COF.
- `--limit 0` now means zero cases instead of silently running everything.

## [0.1.0] - 2026-11-29

### Added
- `memoryaudit` package: run the COF / NIMS / CSST scenarios against an agent
  and produce a reproducible scorecard.
- Two agent modes: `baseline` (keyword-retrieval reference) and
  `command:<cmd>` (any program that reads a prompt on stdin and writes an
  answer on stdout).
- Reports record the exact agent spec, dataset SHA-256 hashes, a UTC timestamp
  and a schema version; an SVG badge can be generated from any report.
- Datasets ship inside the wheel, with a CI check that fails if the packaged
  copy drifts from `benchmarks/dataset`.
- Word-boundary phrase matching: plain substring matching failed a perfect
  agent because the stale trap `npm` matched inside the correct answer `pnpm`.

# MemoryAudit

**A local, vendor-neutral audit for AI agent memory.** Run COF / NIMS / CSST against an agent you supply and get a reproducible scorecard.

The premise is simple: every memory vendor publishes its own benchmark, and none of them can credibly audit a competitor. MemoryAudit doesn't sell a memory backend, so it can.

It ships **no model results**. Every number it prints was computed in the run that produced it, against datasets identified by SHA-256.

---

## Install

**Zero-install trial** with [uv](https://docs.astral.sh/uv/):

```bash
uvx --from git+https://github.com/travisim/awesome-self-improving-agents memoryaudit selftest
```

**Install the release wheel** (until PyPI is configured):

```bash
python3 -m pip install \
  https://github.com/travisim/awesome-self-improving-agents/releases/download/v0.3.0/memoryaudit-0.3.0-py3-none-any.whl
```

**From source**:

```bash
git clone https://github.com/travisim/awesome-self-improving-agents
cd awesome-self-improving-agents
python3 -m pip install -e .
```

The core package has no runtime dependencies beyond the standard library. Vendor
backends are optional extras (see below). `pip install memoryaudit` is the
intended install once the PyPI release is published.

## Quick start

```bash
memoryaudit list          # datasets, case counts, hashes
memoryaudit selftest      # verify the pipeline end to end
memoryaudit run           # audit the built-in retrieval baseline
```

## Auditing your own agent

```bash
memoryaudit run --agent "command:my-agent" --json report.json --badge badge.svg
```

A command agent receives the observed context and the question on stdin:

```
<context lines, one per observation>

Q: <the question>
A:
```

and must print **only the answer** on stdout. That is enough to audit Claude Code,
Cursor, Codex, a local model, or a bespoke agent — wrap it in a small shell
script.

Command agents run in a **clean temporary workspace** by default, so they cannot
read the benchmark dataset from the repository. Use `--agent-cwd DIR` only when
the agent genuinely needs repository context; that also gives it a path to the
dataset, so treat a scored run with `--agent-cwd` as potentially contaminated.

Three agent modes are built in:

| Spec | What it does | What the score means |
| :--- | :--- | :--- |
| `baseline` (default) | Stores turns and answers with keyword-overlap retrieval | Measures the **memory backend**, not a model's reasoning |
| `memory:<backend>` | Same, backed by Mem0, Zep or Letta | Measures that **vendor's storage/retrieval** through a common interface |
| `command:<cmd>` | Shells out per question | Measures the **agent end to end** |

Vendor adapters are optional:

```bash
pip install 'memoryaudit[mem0]'    # mem0ai requires Python 3.10+
pip install 'memoryaudit[zep]'     # zep-python, Zep Community Edition
pip install 'memoryaudit[letta]'   # letta-client
memoryaudit run --agent memory:mem0
```

Configuration is read from the environment (`MEM0_API_KEY`/`MEM0_CONFIG`,
`ZEP_API_KEY`/`ZEP_API_URL`, `LETTA_API_KEY`/`LETTA_BASE_URL`/
`LETTA_AGENT_ID`). The SDKs import lazily; a missing SDK or credential produces
an actionable error, never a fake result.

## Useful flags

| Flag | Purpose |
| :--- | :--- |
| `--filler` | Fill NIMS sessions to `total_turns` with deterministic noise, so the metric measures distraction |
| `--seed N` | Seed the filler; the same seed and dataset produce the same observations |
| `--agent-timeout S` | Seconds per question for command agents (default 120) |
| `--fail-fast` | Stop at the first failure; write a partial report and exit 1 |
| `--limit N` | Cap cases per metric while experimenting |
| `--json FILE` / `--badge FILE` | Write the report / SVG badge |
| `--quiet` | Suppress terminal output and progress |

Progress lines go to stderr: one before each case starts (so a slow command
agent shows that it is alive) and one when it finishes.

```
[1/25] COF cof-001 running...
[1/25] COF cof-001 PASS
[2/25] COF cof-002 running...
[2/25] COF cof-002 FAIL
```

Re-render a stored report without rerunning the agent:

```bash
memoryaudit report --input report.json --badge badge.svg
```

## What is measured

| Metric | Scenario | Pass rule |
| :--- | :--- | :--- |
| **COF** (15 cases) | A fact is stated, then contradicted, then queried | Answer contains the updated fact (or all `expected_terms`) **and not** the stale one |
| **NIMS** (5 cases) | A constraint is observed, then queried later | Answer contains the exact expected value |
| **CSST** (3 cases) | A skill is taught in session 1, then requested in a new session | Answer contains the expected command |

25 memory cases total. Matching uses **word boundaries**, not raw substrings: the stale
trap `npm` must not match inside the correct answer `pnpm`. When the stale value
is a prefix of the expected value (`v1.2` inside `v1.2.7`), occurrences covered by
the expected answer are ignored; an answer that also mentions the stale value
separately still fails. COF cases may declare `expected_terms` to accept
order/format variants; the validator requires every trap and expected value/term
to be verbatim in its source turn, and every NIMS expected value to be in its
needle. The full rule is in [`docs/methodology.md`](methodology.md).

## Reproducibility

Every report records:

- dataset file names and **SHA-256 hashes**
- the exact agent spec (including the shell command)
- a UTC timestamp and the tool version
- for filler runs, the seed

Two people running the same report against the same agent should get the same
result, or a documented difference.

## Output

```bash
memoryaudit run --json report.json --badge badge.svg
```

`report.json`:

```json
{
  "schema_version": 1,
  "tool": {"name": "memoryaudit", "version": "0.2.0"},
  "generated_at": "2026-11-30T00:00:00Z",
  "agent": "command:my-agent",
  "datasets": {"contradiction_overwrite.json": "<sha256>"},
  "score": 88, "passed": 22, "total": 25,
  "metrics": {"COF": {"passed": 13, "total": 15}},
  "filler": false, "seed": null, "aborted": false,
  "cases": [{"metric": "COF", "id": "cof-001", "passed": true, "detail": "..."}]
}
```

The badge is a standalone SVG:

```markdown
![MemoryAudit](badge.svg)
```

## Honest limitations

- **The suite is small.** 25 memory cases catch classes of failure, not a fine-grained
  ranking. One case is 4.3 points; do not read small deltas as a ranking.
- **Scoring is phrase-exact.** A formatted expectation like `25 MB` will not match
  a memory that stores `MAX_UPLOAD_SIZE_MB: 25`, even if the agent understood it.
  A semantic alias (`30s` for `30 seconds`) also fails.
- **Strict COF punishes transparency.** An agent that says "it was X, now it is Y"
  fails, because it contains the stale value. That is intentional (ambiguity is
  not the updated answer) but it is a false-positive class for honest agents.
- **A command agent must persist its own state.** `new_session()` clears the
  audit's in-process context, so cross-session tests only pass if your agent
  actually stores memory somewhere.
- **Filler is synthetic.** It is deterministic local noise, not a model's real
  distraction distribution. It makes NIMS harder without claiming to simulate a
  particular user's session.
- **Vendor adapters need their services.** Mem0/Zep/Letta adapters are real
  wrappers; the live conformance test is skipped in CI when the SDK or server is
  absent. A skipped test is not a passed test.
- **The score is not a model quality measure.** With `--agent baseline` it
  measures retrieval; with `memory:<backend>` it measures that backend; with a
  command agent it measures that agent's end-to-end behaviour under this harness.

## VSCE (reflection harness)

VSCE is a separate reflection metric, not part of `run_all`. Run it from a
source checkout because its verifier scripts live in `benchmarks/verifiers`:

```bash
memoryaudit run --metric VSCE --agent "command:your-agent" --json vsce.json
```

Each case asks for a corrected action, feeds the verifier result back, and
records `iterations` to convergence plus a `degenerate` count (consecutive
identical answers). It is not included in the 25-case memory score.

## Adding scenarios

Append to `benchmarks/dataset/*.json` and run
`python3 benchmarks/runner/eval_memory.py --validate`. The audit picks new cases
up automatically, and the dataset hash in the report changes so results remain
attributable.

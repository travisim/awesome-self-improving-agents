# MemoryAudit

**A local, vendor-neutral audit for AI agent memory.** Run COF / NIMS / CSST against an agent you supply and get a reproducible scorecard.

The premise is simple: every memory vendor publishes its own benchmark, and none of them can credibly audit a competitor. MemoryAudit doesn't sell a memory backend, so it can.

It ships **no model results**. Every number it prints was computed in the run that produced it, against datasets identified by SHA-256.

---

## Install

```bash
git clone https://github.com/travisim/awesome-self-improving-agents
cd awesome-self-improving-agents
pip install -e .
```

No runtime dependencies beyond the standard library.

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

and must print **only the answer** on stdout. That is enough to audit Claude Code, Cursor, Codex, a local model, or a bespoke agent — wrap it in a small shell script.

Two agent modes are built in:

| Spec | What it does | What the score means |
| :--- | :--- | :--- |
| `baseline` (default) | Stores turns and answers with keyword-overlap retrieval | Measures the **memory backend**, not a model's reasoning |
| `command:<cmd>` | Shells out per question | Measures the **agent end to end** |

## What is measured

| Metric | Scenario | Pass rule |
| :--- | :--- | :--- |
| **COF** | A fact is stated, then contradicted, then queried | Answer contains the updated fact **and not** the stale one |
| **NIMS** | A constraint is observed, then queried later | Answer contains the exact expected value |
| **CSST** | A skill is taught in session 1, then requested in a new session | Answer contains the expected command |

Matching uses **word boundaries**, not raw substrings: the stale trap `npm` must not match inside the correct answer `pnpm`.

## Reproducibility

Every report records:

- dataset file names and **SHA-256 hashes**
- the exact agent spec (including the shell command)
- a UTC timestamp and the tool version

Two people running the same report against the same agent should get the same result, or a documented difference.

## Output

```bash
memoryaudit run --json report.json --badge badge.svg
```

`report.json`:

```json
{
  "schema_version": 1,
  "tool": {"name": "memoryaudit", "version": "0.1.0"},
  "generated_at": "2026-11-29T00:00:00Z",
  "agent": "command:my-agent",
  "datasets": {"contradiction_overwrite.json": "<sha256>"},
  "score": 87, "passed": 13, "total": 15,
  "metrics": {"COF": {"passed": 6, "total": 7}},
  "cases": [{"metric": "COF", "id": "cof-001", "passed": true, "detail": "..."}]
}
```

The badge is a standalone SVG:

```markdown
![MemoryAudit](badge.svg)
```

## Honest limitations

- **NIMS does not simulate filler turns.** It checks whether the constraint survives into memory, not whether a model is distracted by 100 turns of noise. The dataset records `total_turns`; a filler generator is a welcome contribution.
- **A command agent must persist its own state.** `new_session()` clears the audit's in-process context, so cross-session tests only pass if your agent actually stores memory somewhere.
- **15 cases is small.** It catches classes of failure, not a fine-grained ranking. Adding scenarios is the highest-value contribution.
- **The score is not a model quality measure.** With `--agent baseline` it measures retrieval; with a command agent it measures that agent's end-to-end behaviour under this harness.

## Adding scenarios

Append to `benchmarks/dataset/*.json` and run `python3 benchmarks/runner/eval_memory.py --validate`. The audit picks new cases up automatically, and the dataset hash in the report changes so results remain attributable.

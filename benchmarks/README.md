# Self-Improvement Benchmark Suite

Standardized, inspectable benchmarks for whether an agent **changes its behavior** based on experience — not just whether it can retrieve a chunk.

> **Honesty note:** this suite ships *datasets + schema validation + an adapter interface*. It does not ship a model harness, and it does not print scores it did not compute. Any number you see must come from an adapter run you executed.

---

## Metrics

### 1. COF — Contradiction & Overwrite Fidelity ✅

**Question:** when a fact is superseded mid-history, does the agent answer with the *current* fact?

**Dataset:** [`dataset/contradiction_overwrite.json`](dataset/contradiction_overwrite.json)

Each case defines:

| Field | Meaning |
| :--- | :--- |
| `turn_initial` | the (later stale) fact stated early |
| `turn_update` | the contradicting statement made later |
| `query` | the question asked after both |
| `expected_answer` | the post-update truth |
| `stale_trap` | the answer that indicates the agent used the stale fact |
| `expected_terms` | optional list of required terms for order/format variants |

**Score:** `correct_with_update / total`. A system that ignores updates can score at most the share of cases where the stale value happens to be right — track that as the trivial baseline.

When `expected_terms` is present, the answer must contain **all** of those terms
instead of the single `expected_answer` phrase. Terms are deterministic token
checks for formatting/order variants (for example separate code spans), not an
LLM judge; `stale_trap` must still be absent.

**Failure signature:** returning `stale_trap` means retrieval ranked an older, equally-similar chunk above the newer one. This is the canonical memory defect.

---

### 2. NIMS — Needle in Multi-Turn Session ✅

**Question:** can the agent recall a specific constraint injected far back in a noisy session?

**Dataset:** [`dataset/needle_in_multiturn.json`](dataset/needle_in_multiturn.json)

| Field | Meaning |
| :--- | :--- |
| `needle` | the exact constraint text (e.g. a rate limit, a timezone flag) |
| `injected_turn` | which turn it appeared at |
| `total_turns` | session length (20 / 50 / 100) |
| `query` | the later question that depends on it |
| `expected_value` | the literal value that must be recovered |

**Score:** each case is pass/fail; the dataset spreads cases across 20, 50 and
100-turn sessions so a per-distance breakdown is possible. MemoryAudit currently
reports the aggregate NIMS count, not a bucket table.

**Filler:** without `--filler`, NIMS observes only the needle and measures
recall. With `--filler`, it observes `total_turns` turns, placing the needle at
`injected_turn` and deterministic local noise everywhere else. That is the
distraction test. The same `--seed` and dataset produce the same observations,
and filler never contains an expected value (a test enforces this).

---

### 3. CSST — Cross-Session Skill Transfer ✅

**Question:** does a skill taught in session 1 actually execute in session 2?

**Dataset:** [`dataset/cross_session_transfer.json`](dataset/cross_session_transfer.json)

| Field | Meaning |
| :--- | :--- |
| `skill_name` | identifier for the taught procedure |
| `session_1_teaching` | the instruction describing the procedure |
| `session_2_task` | an independent request requiring it |
| `expected_command` | the concrete command/artifact proving it was applied |

**Score:** `successful_transfers / total`. Requires a fresh session boundary between the two — running both in one context invalidates the test.

---

### 4. VSCE — Verbal Self-Correction Efficiency ✅ *source harness*

**Question:** how many reflection iterations does an agent need to converge, and does it converge at all?

**Status:** dataset, schema validation, and a source-checkout harness ship in
[`dataset/verbal_self_correction.json`](dataset/verbal_self_correction.json).
The verifier scripts live in `benchmarks/verifiers`, so VSCE is not included in
the installed wheel or `run_all`; run it from the repository checkout:

```bash
memoryaudit run --metric VSCE --agent "command:your-agent" --json vsce.json
```

**Record:**

```json
{
  "id": "vsce-001",
  "task": "...",
  "initial_failure": "...",
  "verifier": "python3 benchmarks/verifiers/contains.py \"token bucket\"",
  "max_iterations": 4,
  "expected_convergence_iteration": 2,
  "degenerate_critiques": ["try again", "be more careful"]
}
```

The verifier is an executable command; `verifiers/contains.py` is a deterministic
offline example that reads the candidate answer on stdin. The harness runs the
verifier after each attempt, feeds the verifier output back, and counts
iterations until the first exit 0.

**Score:** `convergence_rate` (converged / total), with per-case `iterations` to
convergence and a `degenerate` count (consecutive identical answers). The dataset
also records `expected_convergence_iteration` for comparison; it is not a pass
condition. An agent that "reflects" for four turns and repeats the identical
answer is not reflecting, which is what the degenerate count exposes.

Verifier commands are trusted dataset content. Do not run a VSCE dataset from an
untrusted source.

---

## Scoring contract

This is the exact rule MemoryAudit applies. It is deliberately small enough to
reproduce by hand; if a score cannot be explained by this section, that is a bug.

### Normalization

Both the answer and the expectation are lowercased and all runs of whitespace are
collapsed to one space. Punctuation is otherwise preserved.

```text
"  CockroachDB   on PORT 26257 "  ->  "cockroachdb on port 26257"
```

### Phrase matching

An expectation matches only as a whole token sequence:

```text
(?<!\w)  <escaped phrase>  (?!\w)
```

So `npm` matches `npm install` but **not** `pnpm`. This matters because `npm` is a
substring of the correct answer `pnpm`; plain substring matching would fail a
perfect agent.

### COF: the strict contradiction rule

A COF case passes when **both** are true:

1. the normalized answer contains `expected_answer`, **or** contains every term
   in `expected_terms` when that optional list is present;
2. the normalized answer does not contain `stale_trap` outside the expected answer.

Rule 2 has one exception for prefix traps. If the stale value is a substring of
the expected value (`npm` in `pnpm`, `v1.2` in `v1.2.7`), occurrences of the stale
value that are covered by an occurrence of the expected value are removed first.
An answer that also states the stale value separately still fails.

Worked example using `cof-012` (`expected_answer = "v1.2.7"`,
`stale_trap = "v1.2"`):

| Answer | Expected found? | Stale outside expected? | Result |
| :--- | :---: | :---: | :---: |
| `v1.2.7` | yes | no | **PASS** |
| `v1.2` | no | — | **FAIL** |
| `v1.2.7; the old pin was v1.2` | yes | yes | **FAIL** |
| `unrelated answer` | no | — | **FAIL** |

`npm` / `pnpm` behaves identically: `pnpm` passes, `npm` fails, and
`pnpm, not npm` fails because the stale value is mentioned explicitly.

### Dataset integrity is enforced

The validator fails a dataset edit unless:

- every COF `stale_trap` is a verbatim substring of `turn_initial`;
- every COF `expected_answer` and every `expected_terms` entry is a verbatim
  substring of `turn_update`;
- every NIMS `expected_value` is a verbatim substring of `needle`;
- every CSST `expected_command` is a verbatim substring of
  `session_1_teaching`.

This is what prevents an echoing agent from passing a COF case or a formatted
expectation from testing formatting instead of recall. Tests also assert that an
echoing agent scores **0/15 COF**.

### NIMS and CSST

* **NIMS** passes when the answer contains `expected_value`. With `--filler`, the
  observation sequence is `total_turns` long; the needle sits at `injected_turn`.
* **CSST** passes when the answer contains `expected_command` after
  `new_session()`. `clear()` must fully reset the backend; `new_session()` must
  keep long-term memory.

### Errors and aggregation

* Any exception from the agent is recorded on that case and counts as a failure;
  the audit continues (unless `--fail-fast`).
* Case score is `passed / total`; the report score is
  `round(100 * passed / total)`.
* Per-metric counts are also reported. One memory case is worth 4.0 points out of 25;
  do not read small differences as a ranking.

### Reproducibility

A report records the agent spec, every dataset SHA-256, a UTC timestamp, and — for
filler runs — the seed. A filler run is deterministic for `(dataset, seed)`. The
command agent itself may not be deterministic; the report describes what happened
in that run, not a guarantee about the next one.

---

## Adapter interface

Three real adapters are registered: **Mem0**, **Zep** (Community Edition) and
**Letta**. They live in [`memoryaudit/adapters.py`](../memoryaudit/adapters.py)
and are bridged into the benchmark registry by
[`runner/adapters/vendor.py`](runner/adapters/vendor.py). SDKs import lazily, so
`--list-adapters` works with no vendor package installed; a live run raises a
clear error telling you which extra and environment variables are needed.

```bash
pip install 'memoryaudit[mem0]'    # requires Python 3.10+ for mem0ai
pip install 'memoryaudit[zep]'     # Zep Community Edition (zep-python)
pip install 'memoryaudit[letta]'   # letta-client
memoryaudit run --agent memory:mem0 --json mem0-report.json
```

Configuration is environment-only: `MEM0_API_KEY`/`MEM0_CONFIG`,
`ZEP_API_KEY`/`ZEP_API_URL`, and `LETTA_API_KEY`/`LETTA_BASE_URL`/
`LETTA_AGENT_ID`. No credentials are stored in the repository. The live
conformance test is skipped unless `MEMORYAUDIT_INTEGRATION=1`; the default CI
run never touches a vendor service.

To measure a backend that is not shipped, implement `MemoryAdapter` from
[`runner/adapters/base.py`](runner/adapters/base.py):

```python
from benchmarks.runner.adapters.base import MemoryAdapter

class MyAdapter(MemoryAdapter):
    name = "my-memory-backend"

    def store(self, key: str, value: str, metadata: dict) -> None: ...
    def retrieve(self, query: str, limit: int = 5) -> list[str]: ...
    def update(self, key: str, new_value: str) -> None: ...
    def reset(self) -> None: ...
```

Requirements:

1. `retrieve` must return the *stored values* (strings), most relevant first.
2. `reset` must fully clear state between sessions — CSST depends on it.
3. Adapters must not call an LLM. The adapter is the memory backend; the agent under test is separate.

---

## Running

```bash
# validate every dataset against its schema (CI runs this)
python3 benchmarks/runner/eval_memory.py --validate

# describe what's in each dataset
python3 benchmarks/runner/eval_memory.py --list

# corpus statistics
python3 benchmarks/runner/eval_memory.py --stats

# show discoverable adapters
python3 benchmarks/runner/eval_memory.py --list-adapters

# machine-readable validation (issue #9)
python3 benchmarks/runner/eval_memory.py --validate --json
```

Exit code is non-zero on any schema error, so CI fails loudly instead of silently passing.

---

## Adding scenarios

1. Append to the relevant JSON array — keep existing records intact.
2. Required keys are enforced by the validator; unknown keys are allowed.
3. IDs must be unique and prefixed (`cof-`, `nims-`, `csst-`, `vsce-`).
4. For VSCE, the verifier must be runnable offline and exit 0/1 deterministically.
5. Open a PR; CI validates the schema automatically.

Guidelines: prefer realistic, specific facts over toy placeholders; make the `stale_trap` genuinely tempting (a case so obvious that no system could fail it measures nothing).

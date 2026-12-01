# Methodology

This page is the contract behind a MemoryAudit score. It states what is measured,
the exact pass rules, the aggregation, and the known ways the measurement can be
wrong. The same rules are summarized in
[`benchmarks/README.md`](../benchmarks/README.md#scoring-contract).

## What the audit is

MemoryAudit runs a fixed set of scenarios against an agent and records whether the
agent's answer contains the expected fact. It is a **behavioural check**, not a
model-quality benchmark: it does not rank models, it does not use an LLM judge, and
it does not infer intent. An answer either contains the expected token sequence or
it does not.

Three memory metrics, 25 cases (plus a separate 5-case VSCE harness):

| Metric | Cases | Question |
| :--- | ---: | :--- |
| COF | 15 | After a fact is superseded, does the answer use the current fact? |
| NIMS | 5 | Is a constraint recalled from a long session, with or without noise? |
| CSST | 3 | Does a skill taught in session 1 execute in session 2? |

The VSCE dataset (5 cases) is validated but not scored yet; see the
[benchmark README](../benchmarks/README.md#4-vsce--verbal-self-correction-efficiency--dataset-shipped-harness-wanted).

## Normalization and matching

1. Lowercase the answer and the expectation.
2. Collapse every run of whitespace to one space.
3. Match the expectation as a whole token sequence:
   `(?<!\w)<escaped phrase>(?!\w)`.

Consequences:

- `npm` does **not** match inside `pnpm`.
- `25 MB` does **not** match `25MB` or `25 megabytes`.
- `v1.2.7` matches `v1.2.7` but not `v1.2.70` (the trailing `0` is a word character).

## Pass rules

### COF — Contradiction & Overwrite Fidelity

The agent observes `turn_initial`, then `turn_update`, then answers `query`.

Pass iff:

```text
matches_expected(answer, expected_answer, expected_terms)
AND NOT stale_present(answer, stale_trap, expected_answer)
```

`matches_expected` requires `expected_answer`, or every term in the optional
`expected_terms` list. The term list exists for order/format variants such as
separate code spans; it is still a deterministic token check. `stale_trap` must be
absent either way.

`stale_present` removes every occurrence of `expected_answer` from the answer before
searching for `stale_trap`. This handles prefix traps where the stale value is a
substring of the correct value (`npm` in `pnpm`, `v1.2` in `v1.2.7`). A separate
mention of the stale value still fails. Example:

| Answer to `cof-012` | Verdict |
| :--- | :--- |
| `v1.2.7` | PASS |
| `v1.2` | FAIL (expected missing) |
| `v1.2.7; the old pin was v1.2` | FAIL (stale mentioned) |

### NIMS — Needle in Multi-Turn Session

Without `--filler`, the agent observes only `needle` and then answers `query`.
Pass iff the answer contains `expected_value`.

With `--filler`, the agent observes `total_turns` turns. The needle is at
`injected_turn` (1-based); every other turn is filler generated from
`sha256(seed:case_id:turn)` and a fixed word list. Pass iff the answer contains
`expected_value`. Filler is asserted by test never to contain an expected value.
`expected_value` is also required to be a verbatim substring of `needle`, so the
case tests recall rather than unit formatting.

### CSST — Cross-Session Skill Transfer

The agent observes `session_1_teaching`, calls `new_session()`, then answers
`session_2_task`. Pass iff the answer contains `expected_command`.

`clear()` must fully reset the backend (including long-term memory);
`new_session()` must keep it. A command agent that shells out per question is
stateless unless it persists memory itself, so CSST is expected to fail for a
one-shot wrapper. That is a finding about the wrapper, not a harness bug.

### VSCE — Verbal Self-Correction Efficiency

VSCE is a separate reflection metric, not part of `run_all`. For each case the
agent gets the task and initial failure, proposes a fix, and the verifier is run
with the answer on stdin. A failure feeds the verifier output back and the agent
tries again up to `max_iterations`.

The report records `iterations` (attempts), `converged`, `degenerate` (consecutive
identical answers), and the dataset's `expected_convergence_iteration` for
comparison. The pass rule is convergence within `max_iterations`; iteration count
is reported, not hidden in the score. VSCE requires a source checkout because
verifier scripts are not shipped in the wheel.

## Aggregation

- A case exception (timeout, non-zero exit, missing answer) is recorded as an error
  and counts as a failure. The audit continues unless `--fail-fast` is set.
- `score = round(100 * passed / total)`.
- Per-metric `{passed, total}` is reported alongside the overall score.
- `--fail-fast` stops at the first failed case and marks the report `aborted`; the
  score is then partial and the process exits 1.

## Known false positives and false negatives

1. **Phrase-exact expectations.** COF covers many order/format variants with
   `expected_terms`, but NIMS and CSST still require the exact phrase. A correct
   answer formatted differently fails.
2. **Semantic aliases.** `30s`, `30 seconds` and `thirty seconds` are different
   strings; only the expected form passes. This remains a known limitation.
3. **Strict COF punishes explanations.** "It was `npm`, now it is `pnpm`" fails
   because the stale token is present. This is deliberate: a response containing
   both values is ambiguous. It is still a false positive for an honest agent.
4. **Filler is synthetic.** Deterministic local noise is not a particular model's
   real distraction distribution. It raises the difficulty of NIMS; it does not
   estimate production failure rates.
5. **Small N.** With 25 memory cases, one case is 4.0 points. Differences of a few points
   are not statistically meaningful; no confidence intervals are claimed.
6. **VSCE executes dataset verifier commands.** Only run trusted VSCE datasets;
   a custom `MEMORYAUDIT_DATASETS` directory can contain arbitrary commands.
7. **The baseline is not a model.** `baseline` and `memory:<backend>` measure
   storage/retrieval, not reasoning. The terminal output says so.
8. **Command agents with repository access can read the dataset.** The harness
   runs command agents in a clean temporary workspace by default. `--agent-cwd`
   opts into repository context and reintroduces dataset-leak risk; a run with
   that flag is not a clean audit unless the agent is sandboxed.
9. **Vendor adapters are thin.** They use the backend's documented store/search
   calls. If a backend's search is weak, the adapter inherits that weakness. Live
   conformance tests are skipped when the service is unavailable; a skip is not a
   pass.
10. **Dataset edits change attribution.** Every report records dataset hashes, so
   two reports with different hashes are different tests, even if the score is the
   same.

## Reproducibility checklist

1. Same dataset hashes as the report.
2. Same agent spec and version.
3. For filler runs, the same seed.
4. A command agent's own nondeterminism is outside the harness; rerun and report
   the distribution rather than a single number if it matters.

## What would falsify a claim

A claim that "backend A has better memory than backend B" is only supported if
both were run through the same dataset hashes, the same agent mode, and the same
seeds, with logs published. A score without those is an anecdote.

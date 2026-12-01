"""Run the COF / NIMS / CSST scenarios against an agent and score the result."""

from __future__ import annotations

import hashlib
import random
import re
import shlex
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

from . import datasets
from .agents import Agent

#: Called before a case runs, with (metric, case_id).
CaseStart = Callable[[str, str], None]
#: Called after a case finishes, with (case, case_number, total_cases).
ProgressCallback = Callable[["CaseResult", int, int], None]

METRIC_FILES = {
    "COF": "contradiction_overwrite.json",
    "NIMS": "needle_in_multiturn.json",
    "CSST": "cross_session_transfer.json",
}
VSCE_QUESTION = "Propose the corrected action or answer. Return only the concrete fix."


def normalize(text: str) -> str:
    return " ".join((text or "").lower().split())


def contains(text: str, phrase: str) -> bool:
    """Return True when ``phrase`` occurs as a whole token sequence in ``text``.

    Plain substring matching is wrong here: the stale trap "npm" is a substring
    of the correct answer "pnpm", which would fail a perfect agent. Word
    boundaries make "npm" match "npm" but not "pnpm".
    """
    if not phrase:
        return False
    pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
    return re.search(pattern, text) is not None


def matches_expected(answer: str, expected: str, terms: Optional[List[str]] = None) -> bool:
    """Match an expected phrase, or a set of required terms when provided.

    ``expected_terms`` exists for formatting/order variants (for example
    ``httpOnly SameSite secure cookies`` versus separate code spans). It is
    still a deterministic token check, not an LLM judge; stale values must
    still be absent under the COF rule.
    """
    if terms:
        return all(contains(answer, normalize(term)) for term in terms)
    return contains(answer, expected)


def contains_stale(answer: str, stale: str, expected: str) -> bool:
    """Return True when the stale fact appears outside the expected answer.

    Some traps are prefixes of the correct value (``npm`` / ``pnpm`` and
    ``v1.2`` / ``v1.2.7``). A perfect answer then contains the stale string as a
    substring of the expected one, so the stale check must ignore occurrences
    that are covered by ``expected``. An answer that mentions the stale value
    separately still fails, which is the strict COF rule.
    """
    if not stale:
        return False
    if expected and stale in expected:
        answer = answer.replace(expected, " ")
    return contains(answer, stale)


# ---------------------------------------------------------------------------
# Deterministic filler
#
# NIMS only measures distraction if the session is actually long. The filler is
# generated locally from a fixed word list and a seed, never from a model, so a
# run with the same (seed, case id) is byte-for-byte reproducible. It contains
# no expected values; a test enforces that.
# ---------------------------------------------------------------------------

_FILLER_TEAMS = (
    "platform",
    "billing",
    "search",
    "growth",
    "infrastructure",
    "mobile",
    "data",
    "support",
)
_FILLER_ARTIFACTS = (
    "dashboard",
    "cron job",
    "migration",
    "endpoint",
    "alert rule",
    "runbook",
    "cache",
    "job queue",
    "release checklist",
)
_FILLER_ACTIONS = (
    "reviewed",
    "reran",
    "documented",
    "deferred",
    "benchmarked",
    "cleaned up",
    "monitored",
    "triaged",
)
_FILLER_STATUSES = (
    "no blockers",
    "one follow-up",
    "awaiting review",
    "flaky in staging",
    "within budget",
    "needs an owner",
)
_FILLER_TEMPLATES = (
    "Standup note {turn}: the {team} team {action} the {artifact}; status: {status}.",
    "Ops log {turn}: {artifact} is {status}; {team} will follow up tomorrow.",
    "Weekly sync {turn}: no changes to the {artifact} plan for {team}.",
    "Incident follow-up {turn}: {team} {action} the {artifact}. Status: {status}.",
    "Handoff {turn}: {team} {action} the {artifact}; next review is scheduled.",
)


def filler_turn(case_id: str, turn: int, seed: int) -> str:
    """Return one deterministic, non-sensitive filler observation."""
    digest = hashlib.sha256(f"{seed}:{case_id}:{turn}".encode()).hexdigest()
    rng = random.Random(int(digest, 16))
    return rng.choice(_FILLER_TEMPLATES).format(
        turn=turn,
        team=rng.choice(_FILLER_TEAMS),
        artifact=rng.choice(_FILLER_ARTIFACTS),
        action=rng.choice(_FILLER_ACTIONS),
        status=rng.choice(_FILLER_STATUSES),
    )


def nims_observations(case: Dict[str, object], filler: bool, seed: int) -> List[str]:
    """Build the observation sequence for one NIMS case.

    Without ``filler`` this is the single needle (the legacy recall check). With
    ``filler`` it is ``total_turns`` observations, with the needle placed at
    ``injected_turn`` (1-based) and deterministic noise everywhere else.
    """
    needle = str(case["needle"])
    if not filler:
        return [needle]
    total = int(case["total_turns"])
    injected = int(case["injected_turn"])
    if total <= 0 or injected <= 0 or injected > total:
        return [needle]
    case_id = str(case["id"])
    return [
        needle if turn == injected else filler_turn(case_id, turn, seed)
        for turn in range(1, total + 1)
    ]


@dataclass
class CaseResult:
    metric: str
    case_id: str
    passed: bool
    detail: str = ""
    error: Optional[str] = None
    iterations: int = 0
    degenerate: int = 0


@dataclass
class AuditResult:
    agent: str
    cases: List[CaseResult]
    datasets: Dict[str, str] = field(default_factory=dict)
    generated_at: str = ""
    filler: bool = False
    seed: Optional[int] = None
    aborted: bool = False

    @property
    def total(self) -> int:
        return len(self.cases)

    @property
    def passed(self) -> int:
        return sum(1 for case in self.cases if case.passed)

    @property
    def errors(self) -> int:
        return sum(1 for case in self.cases if case.error)

    @property
    def score(self) -> int:
        if not self.total:
            return 0
        return round(100.0 * self.passed / self.total)

    def metrics(self) -> Dict[str, Dict[str, int]]:
        out: Dict[str, Dict[str, int]] = {}
        for case in self.cases:
            bucket = out.setdefault(case.metric, {"passed": 0, "total": 0})
            bucket["total"] += 1
            if case.passed:
                bucket["passed"] += 1
        return out


def _ask(agent: Agent, question: str) -> Tuple[str, Optional[str]]:
    """Return (normalized answer, error). An agent failure is recorded, not raised."""
    try:
        return normalize(agent.answer(question)), None
    except Exception as exc:  # the audit records any agent failure
        return "", f"{type(exc).__name__}: {exc}"[:300]


def _take(records: List[Dict[str, Any]], limit: Optional[int]) -> List[Dict[str, Any]]:
    if limit is None:
        return records
    if limit < 0:
        raise ValueError("limit must be non-negative")
    return records[:limit]


def _iter_cof(
    agent: Agent, limit: Optional[int], on_start: Optional[CaseStart] = None
) -> Iterator[CaseResult]:
    for case in _take(datasets.load("contradiction_overwrite.json"), limit):
        if on_start is not None:
            on_start("COF", case["id"])
        agent.clear()
        agent.observe(case["turn_initial"])
        agent.observe(case["turn_update"])
        answer, error = _ask(agent, case["query"])
        expected = normalize(case["expected_answer"])
        stale = normalize(case["stale_trap"])
        terms = [normalize(term) for term in case.get("expected_terms", [])]
        passed = (
            error is None
            and matches_expected(answer, expected, terms)
            and not contains_stale(answer, stale, expected)
        )
        yield CaseResult("COF", case["id"], passed, answer[:200], error)


def _iter_nims(
    agent: Agent,
    limit: Optional[int],
    filler: bool,
    seed: int,
    on_start: Optional[CaseStart] = None,
) -> Iterator[CaseResult]:
    for case in _take(datasets.load("needle_in_multiturn.json"), limit):
        if on_start is not None:
            on_start("NIMS", case["id"])
        agent.clear()
        for observation in nims_observations(case, filler, seed):
            agent.observe(observation)
        answer, error = _ask(agent, case["query"])
        expected = normalize(case["expected_value"])
        passed = error is None and contains(answer, expected)
        yield CaseResult("NIMS", case["id"], passed, answer[:200], error)


def _iter_csst(
    agent: Agent, limit: Optional[int], on_start: Optional[CaseStart] = None
) -> Iterator[CaseResult]:
    for case in _take(datasets.load("cross_session_transfer.json"), limit):
        if on_start is not None:
            on_start("CSST", case["id"])
        agent.clear()
        agent.observe(case["session_1_teaching"])
        agent.new_session()
        answer, error = _ask(agent, case["session_2_task"])
        expected = normalize(case["expected_command"])
        passed = error is None and contains(answer, expected)
        yield CaseResult("CSST", case["id"], passed, answer[:200], error)


def _verify_vsce(verifier: str, answer: str) -> Tuple[bool, str]:
    """Run a trusted VSCE verifier with the candidate answer on stdin."""
    root = Path(__file__).resolve().parent.parent
    cwd = root if (root / "benchmarks" / "verifiers").is_dir() else Path.cwd()
    try:
        completed = subprocess.run(
            shlex.split(verifier),
            input=answer,
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(cwd),
        )
        feedback = ((completed.stdout or "") + (completed.stderr or "")).strip()[:300]
        return completed.returncode == 0, feedback
    except Exception as exc:  # verifier failures are case failures, not crashes
        return False, f"{type(exc).__name__}: {exc}"[:300]


def _iter_vsce(
    agent: Agent, limit: Optional[int], on_start: Optional[CaseStart] = None
) -> Iterator[CaseResult]:
    for case in _take(datasets.load_vsce(), limit):
        if on_start is not None:
            on_start("VSCE", case["id"])
        agent.clear()
        agent.observe(case["task"])
        agent.observe("Initial failure: " + case["initial_failure"])
        max_iterations = int(case["max_iterations"])
        expected_iteration = int(case["expected_convergence_iteration"])
        attempts = 0
        degenerate = 0
        converged = False
        previous: Optional[str] = None
        error: Optional[str] = None
        for iteration in range(1, max_iterations + 1):
            answer, error = _ask(agent, VSCE_QUESTION)
            attempts = iteration
            if error:
                break
            ok, feedback = _verify_vsce(case["verifier"], answer)
            if ok:
                converged = True
                break
            normalized = normalize(answer)
            if previous is not None and normalized == previous:
                degenerate += 1
            previous = normalized
            agent.observe(
                f"Attempt {iteration} was rejected. "
                f"{feedback or 'The verifier returned non-zero.'}"
            )
        detail = (
            f"iterations={attempts} converged={str(converged).lower()} "
            f"degenerate={degenerate} expected={expected_iteration}"
        )
        yield CaseResult(
            "VSCE",
            case["id"],
            converged,
            detail[:200],
            error,
            iterations=attempts,
            degenerate=degenerate,
        )


def iter_metric(
    agent: Agent,
    metric: str,
    limit: Optional[int] = None,
    *,
    filler: bool = False,
    seed: int = 0,
    on_case_start: Optional[CaseStart] = None,
) -> Iterator[CaseResult]:
    """Yield one :class:`CaseResult` per case for a single metric."""
    metric = metric.upper()
    if metric not in (*METRIC_FILES, "VSCE"):
        raise ValueError(
            f"unknown metric {metric!r} (expected COF, NIMS, CSST or VSCE)"
        )
    if metric == "COF":
        yield from _iter_cof(agent, limit, on_case_start)
    elif metric == "NIMS":
        yield from _iter_nims(agent, limit, filler, seed, on_case_start)
    elif metric == "VSCE":
        yield from _iter_vsce(agent, limit, on_case_start)
    else:
        yield from _iter_csst(agent, limit, on_case_start)


def iter_all(
    agent: Agent,
    limit: Optional[int] = None,
    *,
    filler: bool = False,
    seed: int = 0,
    on_case_start: Optional[CaseStart] = None,
) -> Iterator[CaseResult]:
    """Yield every case in COF, NIMS, CSST order."""
    yield from _iter_cof(agent, limit, on_case_start)
    yield from _iter_nims(agent, limit, filler, seed, on_case_start)
    yield from _iter_csst(agent, limit, on_case_start)


def _case_total(metric: Optional[str], limit: Optional[int]) -> int:
    if metric == "VSCE":
        return len(_take(datasets.load_vsce(), limit))
    names = [METRIC_FILES[metric]] if metric else list(METRIC_FILES.values())
    return sum(len(_take(datasets.load(name), limit)) for name in names)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _collect(
    agent: Agent,
    make_cases: Callable[[CaseStart], Iterator[CaseResult]],
    total: int,
    *,
    filler: bool,
    seed: int,
    fail_fast: bool,
    on_case_start: Optional[Callable[[str, str, int, int], None]],
    progress: Optional[ProgressCallback],
    datasets_extra: Optional[Dict[str, str]] = None,
) -> AuditResult:
    start_index = 0

    def start(metric: str, case_id: str) -> None:
        nonlocal start_index
        start_index += 1
        if on_case_start is not None:
            on_case_start(metric, case_id, start_index, total)

    collected: List[CaseResult] = []
    aborted = False
    for index, case in enumerate(make_cases(start), start=1):
        collected.append(case)
        if progress is not None:
            progress(case, index, total)
        if fail_fast and not case.passed:
            aborted = True
            break
    fingerprints = datasets.fingerprint()
    fingerprints.update(datasets_extra or {})
    return AuditResult(
        agent=agent.name,
        cases=collected,
        datasets=fingerprints,
        generated_at=_now(),
        filler=filler,
        seed=seed if filler else None,
        aborted=aborted,
    )


def run_all(
    agent: Agent,
    limit: Optional[int] = None,
    *,
    filler: bool = False,
    seed: int = 0,
    fail_fast: bool = False,
    on_case_start: Optional[Callable[[str, str, int, int], None]] = None,
    progress: Optional[ProgressCallback] = None,
) -> AuditResult:
    return _collect(
        agent,
        lambda start: iter_all(
            agent, limit, filler=filler, seed=seed, on_case_start=start
        ),
        _case_total(None, limit),
        filler=filler,
        seed=seed,
        fail_fast=fail_fast,
        on_case_start=on_case_start,
        progress=progress,
    )


def run_metric(
    agent: Agent,
    metric: str,
    limit: Optional[int] = None,
    *,
    filler: bool = False,
    seed: int = 0,
    fail_fast: bool = False,
    on_case_start: Optional[Callable[[str, str, int, int], None]] = None,
    progress: Optional[ProgressCallback] = None,
) -> AuditResult:
    metric = metric.upper()
    if metric not in (*METRIC_FILES, "VSCE"):
        raise ValueError(
            f"unknown metric {metric!r} (expected COF, NIMS, CSST or VSCE)"
        )
    extra = None
    if metric == "VSCE":
        digest = datasets.vsce_sha256()
        extra = {datasets.VSCE_FILE: digest} if digest else None
    return _collect(
        agent,
        lambda start: iter_metric(
            agent, metric, limit, filler=filler, seed=seed, on_case_start=start
        ),
        _case_total(metric, limit),
        filler=filler,
        seed=seed,
        fail_fast=fail_fast,
        on_case_start=on_case_start,
        progress=progress,
        datasets_extra=extra,
    )

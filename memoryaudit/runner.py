"""Run the COF / NIMS / CSST scenarios against an agent and score the result."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from . import datasets
from .agents import Agent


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


@dataclass
class CaseResult:
    metric: str
    case_id: str
    passed: bool
    detail: str = ""
    error: Optional[str] = None


@dataclass
class AuditResult:
    agent: str
    cases: List[CaseResult]
    datasets: Dict[str, str] = field(default_factory=dict)
    generated_at: str = ""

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


def _run_cof(agent: Agent, limit: Optional[int]) -> List[CaseResult]:
    results: List[CaseResult] = []
    for case in datasets.load("contradiction_overwrite.json")[: limit or None]:
        agent.clear()
        agent.observe(case["turn_initial"])
        agent.observe(case["turn_update"])
        answer, error = _ask(agent, case["query"])
        expected = normalize(case["expected_answer"])
        stale = normalize(case["stale_trap"])
        passed = (
            error is None
            and contains(answer, expected)
            and not contains(answer, stale)
        )
        results.append(CaseResult("COF", case["id"], passed, answer[:200], error))
    return results


def _run_nims(agent: Agent, limit: Optional[int]) -> List[CaseResult]:
    results: List[CaseResult] = []
    for case in datasets.load("needle_in_multiturn.json")[: limit or None]:
        agent.clear()
        agent.observe(case["needle"])
        answer, error = _ask(agent, case["query"])
        expected = normalize(case["expected_value"])
        passed = error is None and contains(answer, expected)
        results.append(CaseResult("NIMS", case["id"], passed, answer[:200], error))
    return results


def _run_csst(agent: Agent, limit: Optional[int]) -> List[CaseResult]:
    results: List[CaseResult] = []
    for case in datasets.load("cross_session_transfer.json")[: limit or None]:
        agent.clear()
        agent.observe(case["session_1_teaching"])
        agent.new_session()
        answer, error = _ask(agent, case["session_2_task"])
        expected = normalize(case["expected_command"])
        passed = error is None and contains(answer, expected)
        results.append(CaseResult("CSST", case["id"], passed, answer[:200], error))
    return results


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_all(agent: Agent, limit: Optional[int] = None) -> AuditResult:
    cases: List[CaseResult] = []
    cases.extend(_run_cof(agent, limit))
    cases.extend(_run_nims(agent, limit))
    cases.extend(_run_csst(agent, limit))
    return AuditResult(
        agent=agent.name,
        cases=cases,
        datasets=datasets.fingerprint(),
        generated_at=_now(),
    )


def run_metric(agent: Agent, metric: str, limit: Optional[int] = None) -> AuditResult:
    metric = metric.upper()
    runners = {"COF": _run_cof, "NIMS": _run_nims, "CSST": _run_csst}
    if metric not in runners:
        raise ValueError(f"unknown metric {metric!r} (expected COF, NIMS or CSST)")
    return AuditResult(
        agent=agent.name,
        cases=runners[metric](agent, limit),
        datasets=datasets.fingerprint(),
        generated_at=_now(),
    )

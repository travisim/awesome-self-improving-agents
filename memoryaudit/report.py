"""Render an audit as terminal output, JSON, or an SVG badge."""

from __future__ import annotations

from typing import Any, Dict

from . import __version__
from .runner import AuditResult

SCHEMA_VERSION = 1


def to_dict(result: AuditResult) -> Dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "tool": {"name": "memoryaudit", "version": __version__},
        "generated_at": result.generated_at,
        "agent": result.agent,
        "datasets": result.datasets,
        "score": result.score,
        "passed": result.passed,
        "total": result.total,
        "metrics": result.metrics(),
        "cases": [
            {
                "metric": case.metric,
                "id": case.case_id,
                "passed": case.passed,
                "error": case.error,
                "detail": case.detail,
            }
            for case in result.cases
        ],
    }


def _status(case: Any) -> str:
    if case.error:
        return "ERROR"
    return "PASS" if case.passed else "FAIL"


def render_terminal(result: AuditResult) -> str:
    lines = [f"MemoryAudit {__version__}", f"agent: {result.agent}", ""]
    header = f"{'METRIC':<6} {'CASE':<12} {'RESULT':<6} ANSWER (truncated)"
    lines.append(header)
    lines.append("-" * len(header))
    lines.extend(
        f"{case.metric:<6} {case.case_id:<12} {_status(case):<6} {case.detail}"
        for case in result.cases
    )
    lines.append("")
    for metric, bucket in sorted(result.metrics().items()):
        lines.append(f"{metric:<6} {bucket['passed']}/{bucket['total']}")
    lines.append("")
    lines.append(
        f"SCORE: {result.score}/100  ({result.passed}/{result.total} cases)"
    )
    errors = sum(1 for case in result.cases if case.error)
    if errors:
        lines.append(
            f"note: {errors} case(s) errored before scoring. Errors count as failures."
        )
    if result.agent.startswith("baseline:"):
        lines.append(
            "note: this is a retrieval baseline, not a model score. Run with "
            "--agent 'command:<your agent>' for an agent result."
        )
    return "\n".join(lines)


def _color(score: int) -> str:
    if score >= 80:
        return "#2f9e44"
    if score >= 50:
        return "#e8a317"
    return "#d64545"


def badge_svg(score: int, label: str = "memory audit") -> str:
    score = max(0, min(100, int(score)))
    color = _color(score)
    left = 96
    right = 44
    width = left + right
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="20" role="img" '
        f'aria-label="{label}: {score} out of 100">'
        f"<title>{label}: {score}/100</title>"
        f'<rect width="{width}" height="20" rx="3" fill="#555"/>'
        f'<rect x="{left}" width="{right}" height="20" rx="3" fill="{color}"/>'
        '<g fill="#fff" text-anchor="middle" '
        'font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">'
        f'<text x="{left // 2}" y="14">{label}</text>'
        f'<text x="{left + right // 2}" y="14">{score}/100</text>'
        "</g></svg>"
    )


def badge_from_json(payload: Dict[str, Any]) -> str:
    score = int(payload.get("score", 0))
    return badge_svg(score)

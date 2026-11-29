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
                "detail": case.detail,
            }
            for case in result.cases
        ],
    }


def render_terminal(result: AuditResult) -> str:
    lines = []
    lines.append("MemoryAudit %s" % __version__)
    lines.append("agent: %s" % result.agent)
    lines.append("")
    header = "%-6s %-12s %-6s %s" % ("METRIC", "CASE", "RESULT", "ANSWER (truncated)")
    lines.append(header)
    lines.append("-" * len(header))
    for case in result.cases:
        lines.append(
            "%-6s %-12s %-6s %s"
            % (case.metric, case.case_id, "PASS" if case.passed else "FAIL", case.detail)
        )
    lines.append("")
    for metric, bucket in sorted(result.metrics().items()):
        lines.append(
            "%-6s %d/%d" % (metric, bucket["passed"], bucket["total"])
        )
    lines.append("")
    lines.append("SCORE: %d/100  (%d/%d cases)" % (result.score, result.passed, result.total))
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
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="20" role="img" '
        'aria-label="%s: %d out of 100">'
        "<title>%s: %d/100</title>"
        '<rect width="%d" height="20" rx="3" fill="#555"/>'
        '<rect x="%d" width="%d" height="20" rx="3" fill="%s"/>'
        '<g fill="#fff" text-anchor="middle" '
        'font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">'
        '<text x="%d" y="14">%s</text>'
        '<text x="%d" y="14">%d/100</text>'
        "</g></svg>"
        % (
            width,
            label,
            score,
            label,
            score,
            width,
            left,
            right,
            color,
            left // 2,
            label,
            left + right // 2,
            score,
        )
    )


def badge_from_json(payload: Dict[str, Any]) -> str:
    score = int(payload.get("score", 0))
    return badge_svg(score)

"""Command line interface for MemoryAudit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__, datasets, report, runner
from .agents import build_agent


def _cmd_run(args: argparse.Namespace) -> int:
    agent = build_agent(args.agent)
    if args.metric == "all":
        result = runner.run_all(agent, limit=args.limit)
    else:
        result = runner.run_metric(agent, args.metric, limit=args.limit)

    if not args.quiet:
        print(report.render_terminal(result))

    if args.json_out:
        payload = report.to_dict(result)
        Path(args.json_out).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        if not args.quiet:
            print(f"\nwrote {args.json_out}")

    if args.badge_out:
        Path(args.badge_out).write_text(report.badge_svg(result.score))
        if not args.quiet:
            print(f"wrote {args.badge_out}")

    return 0


def _cmd_list(_args: argparse.Namespace) -> int:
    counts = datasets.counts()
    fingerprints = datasets.fingerprint()
    print(f"{'METRIC':<6} {'FILE':<34} {'CASES':>6}  SHA256")
    for name, metric in datasets.METRIC_BY_FILE.items():
        if name in fingerprints:
            print(
                f"{metric:<6} {name:<34} {counts.get(metric, 0):>6}  "
                f"{fingerprints[name][:16]}"
            )
    return 0


def _cmd_badge(args: argparse.Namespace) -> int:
    payload = json.loads(Path(args.input).read_text())
    Path(args.out).write_text(report.badge_from_json(payload))
    print(f"wrote {args.out}")
    return 0


def _cmd_selftest(_args: argparse.Namespace) -> int:
    agent = build_agent("baseline")
    result = runner.run_all(agent)
    if result.total == 0:
        print("selftest FAILED: no cases ran", file=sys.stderr)
        return 1
    print(
        f"selftest OK: {result.total} cases, baseline score {result.score}/100"
    )
    print("(baseline is a keyword-retrieval reference, not a model score)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="memoryaudit",
        description="Audit an AI agent's memory with COF / NIMS / CSST and produce a reproducible scorecard.",
    )
    parser.add_argument("--version", action="version", version=f"memoryaudit {__version__}")
    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="run the audit against an agent")
    run.add_argument(
        "--agent",
        default="baseline",
        help="'baseline' for the keyword-retrieval reference, or 'command:<shell command>' "
        "for any program that reads a prompt on stdin and writes an answer on stdout",
    )
    run.add_argument("--metric", choices=["all", "COF", "NIMS", "CSST"], default="all")
    run.add_argument("--limit", type=int, default=None, help="cap cases per metric")
    run.add_argument("--json", dest="json_out", default=None, help="write a JSON report here")
    run.add_argument("--badge", dest="badge_out", default=None, help="write an SVG badge here")
    run.add_argument("--quiet", action="store_true")
    run.set_defaults(func=_cmd_run)

    list_cmd = sub.add_parser("list", help="list datasets, case counts and hashes")
    list_cmd.set_defaults(func=_cmd_list)

    badge = sub.add_parser("badge", help="build a badge from a JSON report")
    badge.add_argument("--input", required=True)
    badge.add_argument("--out", required=True)
    badge.set_defaults(func=_cmd_badge)

    selftest = sub.add_parser("selftest", help="verify the pipeline runs end to end")
    selftest.set_defaults(func=_cmd_selftest)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 0
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

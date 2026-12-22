from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__, __author__, __email__
from .loader import load_config, LoadError
from .reporter import render_json, render_sarif, render_text
from .rules import evaluate

BANNER = f"baysoz-depguard {__version__} — by {__author__} <{__email__}>"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="depguard",
        description=(
            "Offline Dependabot configuration conformance and footgun oracle. "
            f"Built by {__author__} ({__email__})."
        ),
        epilog=f"Built by {__author__} <{__email__}> — https://github.com/yazilimbaysoz-svg/baysoz-depguard",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=BANNER,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    audit = sub.add_parser(
        "audit",
        help="Audit a dependabot.yml file for conformance and risky footguns.",
        description=(
            "Audit a dependabot.yml file offline and emit deterministic findings. "
            f"Built by {__author__} ({__email__})."
        ),
    )
    audit.add_argument(
        "file",
        nargs="?",
        default=".github/dependabot.yml",
        help="Path to dependabot config (default: .github/dependabot.yml).",
    )
    audit.add_argument(
        "--format",
        choices=["text", "json", "sarif"],
        default="text",
        help="Output format (default: text).",
    )
    audit.add_argument(
        "--fail-on",
        choices=["error", "warning", "never"],
        default="error",
        help="Exit non-zero on: error (default), warning (any finding), never.",
    )
    audit.add_argument(
        "--output",
        "-o",
        default=None,
        help="Write report to a file instead of stdout.",
    )

    return parser


def _should_fail(findings, fail_on: str) -> bool:
    if fail_on == "never":
        return False
    if fail_on == "warning":
        return len(findings) > 0
    # default: error
    return any(f.severity == "error" for f in findings)


def cmd_audit(args: argparse.Namespace) -> int:
    source = args.file
    try:
        config = load_config(source)
    except LoadError as exc:
        msg = f"depguard: input error: {exc}"
        print(msg, file=sys.stderr)
        return 2

    findings = evaluate(config, path=str(source))
    # stable ordering
    findings.sort(key=lambda f: (f.path, f.rule_id, f.severity, f.message))

    fmt = args.format
    if fmt == "json":
        report = render_json(findings, source=str(source))
    elif fmt == "sarif":
        report = render_sarif(findings, source=str(source))
    else:
        report = render_text(findings, source=str(source))

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(report, encoding="utf-8")
    else:
        sys.stdout.write(report)

    return 1 if _should_fail(findings, args.fail_on) else 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "audit":
        return cmd_audit(args)
    parser.print_help()
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

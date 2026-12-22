from __future__ import annotations

import json
from typing import Any

from .model import Finding
from . import __version__, __author__, __email__

SEVERITY_TO_SARIF = {
    "error": "error",
    "warning": "warning",
    "note": "note",
}


def render_text(findings: list[Finding], *, source: str) -> str:
    if not findings:
        return f"depguard: PASS {source} (0 findings)"
    lines: list[str] = []
    counts = {"error": 0, "warning": 0, "note": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
        lines.append(f"[{f.severity.upper()}] {f.rule_id} {f.path}: {f.message}")
    summary = (
        f"depguard: FAIL {source} "
        f"(errors={counts.get('error', 0)}, warnings={counts.get('warning', 0)}, "
        f"notes={counts.get('note', 0)}, total={len(findings)})"
    )
    return summary + "\n" + "\n".join(lines)


def render_json(findings: list[Finding], *, source: str) -> str:
    payload = {
        "tool": "baysoz-depguard",
        "version": __version__,
        "author": __author__,
        "email": __email__,
        "source": source,
        "ok": not any(f.severity == "error" for f in findings),
        "summary": _summary(findings),
        "findings": [f.to_dict() for f in findings],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def _summary(findings: list[Finding]) -> dict[str, int]:
    out = {"total": len(findings), "error": 0, "warning": 0, "note": 0}
    for f in findings:
        out[f.severity] = out.get(f.severity, 0) + 1
    return out


def render_sarif(findings: list[Finding], *, source: str) -> str:
    rules: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []
    for f in findings:
        if f.rule_id not in rules:
            rules[f.rule_id] = {
                "id": f.rule_id,
                "name": f.rule_id,
                "shortDescription": {"text": f.rule_id},
                "fullDescription": {"text": f.message},
                "defaultConfiguration": {"level": SEVERITY_TO_SARIF.get(f.severity, "warning")},
                "properties": {"precision": "high", "tags": ["dependabot", "supply-chain", "ci"]},
            }
        result: dict[str, Any] = {
            "ruleId": f.rule_id,
            "level": SEVERITY_TO_SARIF.get(f.severity, "warning"),
            "message": {"text": f.message},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": source},
                        "region": {"startLine": max(1, int(f.line))},
                    }
                }
            ],
        }
        if f.evidence:
            result["properties"] = {"evidence": f.evidence}
        results.append(result)

    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "baysoz-depguard",
                        "version": __version__,
                        "informationUri": "https://github.com/yazilimbaysoz-svg/baysoz-depguard",
                        "organization": "Baysöz Labs",
                        "rules": list(rules.values()),
                    }
                },
                "invocations": [
                    {
                        "executionSuccessful": True,
                        "commandLine": f"depguard audit {source} --format sarif",
                    }
                ],
                "results": results,
            }
        ],
    }
    return json.dumps(sarif, indent=2, ensure_ascii=False) + "\n"

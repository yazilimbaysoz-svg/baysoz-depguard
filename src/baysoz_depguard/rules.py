from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .model import Finding, SEVERITY_ERROR, SEVERITY_WARNING, SEVERITY_NOTE

# Known package ecosystems per GitHub Dependabot docs (2024-2026).
KNOWN_ECOSYSTEMS: set[str] = {
    "bundler",
    "bun",
    "cargo",
    "composer",
    "devcontainers",
    "docker",
    "docker-compose",
    "dotnet-sdk",
    "helm",
    "mix",
    "elm",
    "gitsubmodule",
    "github-actions",
    "gomod",
    "gradle",
    "maven",
    "npm",
    "nuget",
    "pip",
    "pub",
    "swift",
    "terraform",
    "uv",
    # legacy/accepted aliases observed in the wild
    "pipenv",
    "pip-compile",
    "pnpm",
}

# Ecosystems that require directory (or directories) to be meaningful; github-actions allows "/"
ECOSYSTEMS_REQUIRING_DIRECTORY: set[str] = set(KNOWN_ECOSYSTEMS)

VALID_INTERVALS = {"daily", "weekly", "monthly", "quarterly", "semiannually", "yearly", "cron"}
VALID_DAYS = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
VALID_REBASE = {"auto", "disabled"}
VALID_VERSIONING = {"auto", "increase", "increase-if-necessary", "lockfile-only", "widen"}
VALID_UPDATE_TYPES = {
    "major",
    "minor",
    "patch",
    "version-update:semver-major",
    "version-update:semver-minor",
    "version-update:semver-patch",
}
VALID_DEP_TYPES = {"direct", "indirect", "all", "production", "development"}


def _loc(data: Any) -> int:
    # PyYAML nodes lose line numbers after safe_load; we keep a best-effort default.
    return 1


def _is_str_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(x, str) for x in value)


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


@dataclass
class RuleContext:
    path: str
    config: dict[str, Any]


def evaluate(config: Any, *, path: str = "dependabot.yml") -> list[Finding]:
    findings: list[Finding] = []
    if not isinstance(config, dict):
        return [
            Finding(
                rule_id="DPG001",
                severity=SEVERITY_ERROR,
                message="Top-level document must be a YAML mapping/object.",
                path=path,
                evidence={"actual_type": type(config).__name__},
            )
        ]

    ctx = RuleContext(path=path, config=config)
    _rule_version(ctx, findings)
    _rule_updates_present(ctx, findings)
    _rule_top_level_keys(ctx, findings)

    registries = config.get("registries")
    if registries is not None and not isinstance(registries, dict):
        findings.append(
            Finding(
                rule_id="DPG002",
                severity=SEVERITY_ERROR,
                message="'registries' must be a mapping of registry names to definitions.",
                path=path,
            )
        )
        registries = {}
    if not isinstance(registries, dict):
        registries = {}

    updates = config.get("updates")
    if not isinstance(updates, list):
        return findings

    seen_keys: dict[tuple[str, str, str], int] = {}
    for idx, entry in enumerate(updates):
        if not isinstance(entry, dict):
            findings.append(
                Finding(
                    rule_id="DPG010",
                    severity=SEVERITY_ERROR,
                    message=f"updates[{idx}] must be a mapping/object.",
                    path=path,
                    evidence={"index": idx},
                )
            )
            continue
        _rule_entry(entry, idx, ctx, findings, registries, seen_keys)

    _rule_multi_ecosystem_groups(ctx, findings)
    return findings


def _rule_version(ctx: RuleContext, findings: list[Finding]) -> None:
    version = ctx.config.get("version")
    if version is None:
        findings.append(
            Finding(
                rule_id="DPG003",
                severity=SEVERITY_ERROR,
                message="Missing required top-level 'version' field.",
                path=ctx.path,
            )
        )
        return
    if version != 2:
        findings.append(
            Finding(
                rule_id="DPG003",
                severity=SEVERITY_ERROR,
                message="Top-level 'version' must be 2.",
                path=ctx.path,
                evidence={"actual": version},
            )
        )


def _rule_updates_present(ctx: RuleContext, findings: list[Finding]) -> None:
    updates = ctx.config.get("updates")
    if updates is None:
        findings.append(
            Finding(
                rule_id="DPG004",
                severity=SEVERITY_ERROR,
                message="Missing required top-level 'updates' field.",
                path=ctx.path,
            )
        )
    elif not isinstance(updates, list):
        findings.append(
            Finding(
                rule_id="DPG004",
                severity=SEVERITY_ERROR,
                message="'updates' must be a list.",
                path=ctx.path,
                evidence={"actual_type": type(updates).__name__},
            )
        )
    elif len(updates) == 0:
        findings.append(
            Finding(
                rule_id="DPG005",
                severity=SEVERITY_WARNING,
                message="'updates' is empty; Dependabot will take no action.",
                path=ctx.path,
            )
        )


def _rule_top_level_keys(ctx: RuleContext, findings: list[Finding]) -> None:
    allowed = {
        "version",
        "updates",
        "registries",
        "enable-beta-ecosystems",
        "multi-ecosystem-groups",
    }
    for key in ctx.config:
        if key not in allowed:
            findings.append(
                Finding(
                    rule_id="DPG006",
                    severity=SEVERITY_WARNING,
                    message=f"Unknown top-level key '{key}'.",
                    path=ctx.path,
                    evidence={"key": key},
                )
            )


def _rule_multi_ecosystem_groups(ctx: RuleContext, findings: list[Finding]) -> None:
    groups = ctx.config.get("multi-ecosystem-groups")
    if groups is None:
        return
    if not isinstance(groups, dict):
        findings.append(
            Finding(
                rule_id="DPG007",
                severity=SEVERITY_ERROR,
                message="'multi-ecosystem-groups' must be a mapping.",
                path=ctx.path,
            )
        )
        return
    updates = ctx.config.get("updates")
    defined_members: set[str] = set()
    if isinstance(updates, list):
        for entry in updates:
            if isinstance(entry, dict):
                me = entry.get("multi-ecosystem-group")
                if isinstance(me, str):
                    defined_members.add(me)
    for name, body in groups.items():
        if not isinstance(name, str) or not name:
            findings.append(
                Finding(
                    rule_id="DPG008",
                    severity=SEVERITY_ERROR,
                    message="multi-ecosystem-groups keys must be non-empty strings.",
                    path=ctx.path,
                )
            )
            continue
        if not isinstance(body, dict):
            findings.append(
                Finding(
                    rule_id="DPG008",
                    severity=SEVERITY_ERROR,
                    message=f"multi-ecosystem-group '{name}' must be a mapping.",
                    path=ctx.path,
                    evidence={"group": name},
                )
            )
            continue
        if "schedule" not in body:
            findings.append(
                Finding(
                    rule_id="DPG009",
                    severity=SEVERITY_ERROR,
                    message=f"multi-ecosystem-group '{name}' is missing required 'schedule'.",
                    path=ctx.path,
                    evidence={"group": name},
                )
            )
        else:
            _validate_schedule(
                body.get("schedule"), ctx, findings, f"multi-ecosystem-group '{name}'"
            )
        # warn if group declared but no update references it
        if name not in defined_members:
            findings.append(
                Finding(
                    rule_id="DPG009A",
                    severity=SEVERITY_WARNING,
                    message=(
                        f"multi-ecosystem-group '{name}' is declared but no update entry "
                        "references it."
                    ),
                    path=ctx.path,
                    evidence={"group": name},
                )
            )


def _rule_entry(
    entry: dict[str, Any],
    idx: int,
    ctx: RuleContext,
    findings: list[Finding],
    registries: dict[str, Any],
    seen_keys: dict[tuple[str, str, str], int],
) -> None:
    prefix = f"updates[{idx}]"
    ecosystem = entry.get("package-ecosystem")
    if not isinstance(ecosystem, str) or not ecosystem:
        findings.append(
            Finding(
                rule_id="DPG011",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: missing or invalid 'package-ecosystem'.",
                path=ctx.path,
                evidence={"index": idx},
            )
        )
        return
    if ecosystem not in KNOWN_ECOSYSTEMS:
        findings.append(
            Finding(
                rule_id="DPG012",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: unknown package-ecosystem '{ecosystem}'.",
                path=ctx.path,
                evidence={"ecosystem": ecosystem},
            )
        )

    directory = entry.get("directory")
    directories = entry.get("directories")
    has_dir = isinstance(directory, str)
    has_dirs = _is_str_list(directories) and len(directories) > 0
    if not has_dir and not has_dirs:
        findings.append(
            Finding(
                rule_id="DPG013",
                severity=SEVERITY_ERROR,
                message=(
                    f"{prefix}: must define 'directory' (string) or "
                    "'directories' (non-empty list)."
                ),
                path=ctx.path,
                evidence={"ecosystem": ecosystem},
            )
        )
    if has_dir and has_dirs:
        findings.append(
            Finding(
                rule_id="DPG014",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: 'directory' and 'directories' are mutually exclusive.",
                path=ctx.path,
                evidence={"ecosystem": ecosystem},
            )
        )
    if has_dir and not directory.startswith("/"):
        findings.append(
            Finding(
                rule_id="DPG015",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: 'directory' must start with '/'.",
                path=ctx.path,
                evidence={"directory": directory},
            )
        )
    if has_dirs:
        for d in directories:
            if not isinstance(d, str) or not d.startswith("/"):
                findings.append(
                    Finding(
                        rule_id="DPG015",
                        severity=SEVERITY_ERROR,
                        message=f"{prefix}: each entry in 'directories' must start with '/'.",
                        path=ctx.path,
                        evidence={"directory": d},
                    )
                )

    # schedule
    if "schedule" not in entry:
        # schedule may be omitted only when multi-ecosystem-group is set (inherits group schedule)
        if not entry.get("multi-ecosystem-group"):
            findings.append(
                Finding(
                    rule_id="DPG016",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: missing required 'schedule'.",
                    path=ctx.path,
                    evidence={"ecosystem": ecosystem},
                )
            )
    else:
        _validate_schedule(entry.get("schedule"), ctx, findings, prefix)

    # duplicate detection
    dirs = [directory] if has_dir else (directories if has_dirs else [])
    for d in dirs:
        key = (ecosystem, str(d), str(entry.get("target-branch") or ""))
        if key in seen_keys:
            findings.append(
                Finding(
                    rule_id="DPG017",
                    severity=SEVERITY_ERROR,
                    message=(
                        f"{prefix}: duplicate update block for ecosystem='{ecosystem}' "
                        f"directory='{d}' target-branch='{entry.get('target-branch') or ''}'."
                    ),
                    path=ctx.path,
                    evidence={"first_index": seen_keys[key], "duplicate_index": idx},
                )
            )
        else:
            seen_keys[key] = idx

    _validate_registries_ref(entry, registries, ctx, findings, prefix)
    _validate_groups(entry, ctx, findings, prefix)
    _validate_allow_ignore(entry, ctx, findings, prefix)
    _validate_misc(entry, ctx, findings, prefix)


def _validate_schedule(
    schedule: Any, ctx: RuleContext, findings: list[Finding], prefix: str
) -> None:
    if not isinstance(schedule, dict):
        findings.append(
            Finding(
                rule_id="DPG020",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: 'schedule' must be a mapping.",
                path=ctx.path,
            )
        )
        return
    interval = schedule.get("interval")
    if interval not in VALID_INTERVALS:
        findings.append(
            Finding(
                rule_id="DPG021",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: schedule.interval must be one of {sorted(VALID_INTERVALS)}.",
                path=ctx.path,
                evidence={"actual": interval},
            )
        )
    day = schedule.get("day")
    if day is not None and (not isinstance(day, str) or day.lower() not in VALID_DAYS):
        findings.append(
            Finding(
                rule_id="DPG022",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: schedule.day must be a weekday name.",
                path=ctx.path,
                evidence={"actual": day},
            )
        )
    if interval == "cron":
        cronjob = schedule.get("cronjob")
        if not isinstance(cronjob, str) or not cronjob.strip():
            findings.append(
                Finding(
                    rule_id="DPG023",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: schedule.cronjob is required when interval is 'cron'.",
                    path=ctx.path,
                )
            )
        else:
            # basic 5-field cron sanity check
            parts = cronjob.split()
            if len(parts) != 5:
                findings.append(
                    Finding(
                        rule_id="DPG024",
                        severity=SEVERITY_ERROR,
                        message=(
                            f"{prefix}: schedule.cronjob must have 5 fields "
                            "(min hour dom month dow)."
                        ),
                        path=ctx.path,
                        evidence={"cronjob": cronjob, "fields": len(parts)},
                    )
                )
    tz = schedule.get("timezone")
    if tz is not None and not isinstance(tz, str):
        findings.append(
            Finding(
                rule_id="DPG025",
                severity=SEVERITY_WARNING,
                message=f"{prefix}: schedule.timezone should be a string (IANA tz name).",
                path=ctx.path,
            )
        )
    time_val = schedule.get("time")
    if time_val is not None:
        if not isinstance(time_val, str) or len(time_val) != 5 or time_val[2] != ":":
            findings.append(
                Finding(
                    rule_id="DPG026",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: schedule.time must be in 'HH:MM' format.",
                    path=ctx.path,
                    evidence={"actual": time_val},
                )
            )
        else:
            hh, mm = time_val.split(":", 1)
            if not (hh.isdigit() and mm.isdigit() and 0 <= int(hh) <= 23 and 0 <= int(mm) <= 59):
                findings.append(
                    Finding(
                        rule_id="DPG026",
                        severity=SEVERITY_ERROR,
                        message=f"{prefix}: schedule.time must be a valid 24h 'HH:MM' time.",
                        path=ctx.path,
                        evidence={"actual": time_val},
                    )
                )


def _validate_registries_ref(
    entry: dict[str, Any],
    registries: dict[str, Any],
    ctx: RuleContext,
    findings: list[Finding],
    prefix: str,
) -> None:
    reg = entry.get("registries")
    if reg is None:
        return
    names: list[str] = []
    if isinstance(reg, str):
        names = [reg]
    elif _is_str_list(reg):
        names = list(reg)
    elif isinstance(reg, dict):
        # "registries: '*'" style not allowed as map; but maps sometimes used incorrectly
        findings.append(
            Finding(
                rule_id="DPG030",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: 'registries' must be a string or list of registry names.",
                path=ctx.path,
            )
        )
        return
    else:
        findings.append(
            Finding(
                rule_id="DPG030",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: 'registries' must be a string or list of registry names.",
                path=ctx.path,
            )
        )
        return
    for name in names:
        if name == "*":
            if not registries:
                findings.append(
                    Finding(
                        rule_id="DPG031",
                        severity=SEVERITY_ERROR,
                        message=(
                        f"{prefix}: registries='*' used but no top-level 'registries' "
                        "defined."
                    ),
                        path=ctx.path,
                    )
                )
            continue
        if name not in registries:
            findings.append(
                Finding(
                    rule_id="DPG031",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: references undefined registry '{name}'.",
                    path=ctx.path,
                    evidence={"registry": name},
                )
            )


def _validate_groups(
    entry: dict[str, Any], ctx: RuleContext, findings: list[Finding], prefix: str
) -> None:
    groups = entry.get("groups")
    if groups is None:
        return
    if not isinstance(groups, dict):
        findings.append(
            Finding(
                rule_id="DPG040",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: 'groups' must be a mapping.",
                path=ctx.path,
            )
        )
        return
    for gname, gbody in groups.items():
        if not isinstance(gbody, dict):
            findings.append(
                Finding(
                    rule_id="DPG041",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: group '{gname}' must be a mapping.",
                    path=ctx.path,
                    evidence={"group": gname},
                )
            )
            continue
        has_selector = any(
            k in gbody for k in ("patterns", "dependency-type", "update-types", "exclude-patterns")
        )
        if not has_selector:
            findings.append(
                Finding(
                    rule_id="DPG042",
                    severity=SEVERITY_WARNING,
                    message=(
                        f"{prefix}: group '{gname}' has no selector "
                        "(patterns/dependency-type/update-types)."
                    ),
                    path=ctx.path,
                    evidence={"group": gname},
                )
            )
        dep_type = gbody.get("dependency-type")
        if dep_type is not None and dep_type not in VALID_DEP_TYPES:
            findings.append(
                Finding(
                    rule_id="DPG043",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: group '{gname}' has invalid dependency-type '{dep_type}'.",
                    path=ctx.path,
                    evidence={"group": gname, "dependency-type": dep_type},
                )
            )
        for ut in _as_list(gbody.get("update-types")):
            if ut not in VALID_UPDATE_TYPES:
                findings.append(
                    Finding(
                        rule_id="DPG044",
                        severity=SEVERITY_ERROR,
                        message=f"{prefix}: group '{gname}' has invalid update-types entry '{ut}'.",
                        path=ctx.path,
                        evidence={"group": gname, "update_type": ut},
                    )
                )


def _validate_allow_ignore(
    entry: dict[str, Any], ctx: RuleContext, findings: list[Finding], prefix: str
) -> None:
    allow = entry.get("allow")
    if allow is not None:
        if not isinstance(allow, list):
            findings.append(
                Finding(
                    rule_id="DPG050",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: 'allow' must be a list.",
                    path=ctx.path,
                )
            )
        else:
            for i, item in enumerate(allow):
                if not isinstance(item, dict):
                    findings.append(
                        Finding(
                            rule_id="DPG051",
                            severity=SEVERITY_ERROR,
                            message=f"{prefix}: allow[{i}] must be a mapping.",
                            path=ctx.path,
                        )
                    )
                    continue
                dep_type = item.get("dependency-type")
                if dep_type is not None and dep_type not in VALID_DEP_TYPES:
                    findings.append(
                        Finding(
                            rule_id="DPG052",
                            severity=SEVERITY_ERROR,
                            message=(
                                f"{prefix}: allow[{i}] has invalid dependency-type "
                                f"'{dep_type}'."
                            ),
                            path=ctx.path,
                        )
                    )
    ignore = entry.get("ignore")
    if ignore is not None:
        if not isinstance(ignore, list):
            findings.append(
                Finding(
                    rule_id="DPG053",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: 'ignore' must be a list.",
                    path=ctx.path,
                )
            )
        else:
            for i, item in enumerate(ignore):
                if not isinstance(item, dict):
                    findings.append(
                        Finding(
                            rule_id="DPG054",
                            severity=SEVERITY_ERROR,
                            message=f"{prefix}: ignore[{i}] must be a mapping.",
                            path=ctx.path,
                        )
                    )
                    continue
                for ut in _as_list(item.get("update-types")):
                    if ut not in VALID_UPDATE_TYPES:
                        findings.append(
                            Finding(
                                rule_id="DPG055",
                                severity=SEVERITY_ERROR,
                                message=(
                                f"{prefix}: ignore[{i}] has invalid update-types "
                                f"entry '{ut}'."
                            ),
                                path=ctx.path,
                                evidence={"update_type": ut},
                            )
                        )


def _validate_misc(
    entry: dict[str, Any], ctx: RuleContext, findings: list[Finding], prefix: str
) -> None:
    rebase = entry.get("rebase-strategy")
    if rebase is not None and rebase not in VALID_REBASE:
        findings.append(
            Finding(
                rule_id="DPG060",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: rebase-strategy must be 'auto' or 'disabled'.",
                path=ctx.path,
                evidence={"actual": rebase},
            )
        )
    versioning = entry.get("versioning-strategy")
    if versioning is not None and versioning not in VALID_VERSIONING:
        findings.append(
            Finding(
                rule_id="DPG061",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: invalid versioning-strategy '{versioning}'.",
                path=ctx.path,
                evidence={"actual": versioning},
            )
        )
    open_prs = entry.get("open-pull-requests-limit")
    if open_prs is not None:
        if not isinstance(open_prs, int) or isinstance(open_prs, bool) or open_prs < 0:
            findings.append(
                Finding(
                    rule_id="DPG062",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: open-pull-requests-limit must be a non-negative integer.",
                    path=ctx.path,
                    evidence={"actual": open_prs},
                )
            )
        elif open_prs == 0:
            findings.append(
                Finding(
                    rule_id="DPG062A",
                    severity=SEVERITY_WARNING,
                    message=(
                        f"{prefix}: open-pull-requests-limit is 0; "
                        "security/version updates will be blocked."
                    ),
                    path=ctx.path,
                )
            )
        elif open_prs > 10:
            findings.append(
                Finding(
                    rule_id="DPG063",
                    severity=SEVERITY_NOTE,
                    message=(
                        f"{prefix}: open-pull-requests-limit is {open_prs}; "
                        "Dependabot may create noisy PR bursts."
                    ),
                    path=ctx.path,
                    evidence={"limit": open_prs},
                )
            )
    commit = entry.get("commit-message")
    if commit is not None:
        if not isinstance(commit, dict):
            findings.append(
                Finding(
                    rule_id="DPG064",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: commit-message must be a mapping.",
                    path=ctx.path,
                )
            )
        else:
            prefix_val = commit.get("prefix")
            if prefix_val is not None and (not isinstance(prefix_val, str) or len(prefix_val) > 50):
                findings.append(
                    Finding(
                        rule_id="DPG065",
                        severity=SEVERITY_ERROR,
                        message=f"{prefix}: commit-message.prefix must be a string of <= 50 chars.",
                        path=ctx.path,
                    )
                )
    cooldown = entry.get("cooldown")
    if cooldown is not None and not isinstance(cooldown, dict):
        findings.append(
            Finding(
                rule_id="DPG066",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: cooldown must be a mapping.",
                path=ctx.path,
            )
        )
    elif isinstance(cooldown, dict):
        days = cooldown.get("default-days")
        if days is not None and (not isinstance(days, int) or isinstance(days, bool) or days < 1):
            findings.append(
                Finding(
                    rule_id="DPG067",
                    severity=SEVERITY_ERROR,
                    message=f"{prefix}: cooldown.default-days must be a positive integer.",
                    path=ctx.path,
                    evidence={"actual": days},
                )
            )

    labels = entry.get("labels")
    if labels is not None and not _is_str_list(labels):
        findings.append(
            Finding(
                rule_id="DPG068",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: labels must be a list of strings.",
                path=ctx.path,
            )
        )
    reviewers = entry.get("reviewers")
    if reviewers is not None and not _is_str_list(reviewers):
        findings.append(
            Finding(
                rule_id="DPG069",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: reviewers must be a list of strings.",
                path=ctx.path,
            )
        )
    assignees = entry.get("assignees")
    if assignees is not None and not _is_str_list(assignees):
        findings.append(
            Finding(
                rule_id="DPG070",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: assignees must be a list of strings.",
                path=ctx.path,
            )
        )

    insecure_ext = entry.get("insecure-external-code-execution")
    if insecure_ext is not None and insecure_ext not in {"allow", "deny"}:
        findings.append(
            Finding(
                rule_id="DPG071",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: insecure-external-code-execution must be 'allow' or 'deny'.",
                path=ctx.path,
                evidence={"actual": insecure_ext},
            )
        )
    if insecure_ext == "allow":
        findings.append(
            Finding(
                rule_id="DPG072",
                severity=SEVERITY_WARNING,
                message=(
                    f"{prefix}: insecure-external-code-execution is 'allow'; "
                    "this permits untrusted code execution during updates."
                ),
                path=ctx.path,
            )
        )

    target_branch = entry.get("target-branch")
    if target_branch is not None and (
        not isinstance(target_branch, str) or not target_branch.strip()
    ):
        findings.append(
            Finding(
                rule_id="DPG073",
                severity=SEVERITY_ERROR,
                message=f"{prefix}: target-branch must be a non-empty string.",
                path=ctx.path,
            )
        )

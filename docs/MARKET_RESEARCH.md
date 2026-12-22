# Market Research — baysoz-depguard

**Author:** Baysöz Labs (baysozlabs@proton.me)  
**Date:** 2026-12-22  
**Domain:** devops-platform / supply-chain hygiene / CI gating

## Problem

Dependabot is GitHub's native dependency-update automation. Its configuration lives in `.github/dependabot.yml` and is deceptively small but operationally sharp:

- A wrong `package-ecosystem` or missing `directory` silently means "no updates ever".
- Duplicate update blocks for the same ecosystem+directory are rejected at runtime, not at authoring time.
- `open-pull-requests-limit: 0` disables version updates in a way teams often confuse with "pause noise".
- `insecure-external-code-execution: allow` permits untrusted code execution during manifest updates (a real supply-chain risk for bundler/pip/mix ecosystems).
- `registries` references must point to top-level definitions; typos break private dependency updates.
- Cron schedules require a `cronjob` field and 5-field expressions; bad values are only surfaced after merge.
- Multi-ecosystem groups (a newer Dependabot feature) require a group schedule and at least one member update; miswiring yields silent no-ops.
- `cooldown`, `ignore`/`allow` dependency-type and `update-types` enums are easy to mistype and hard to observe.

In platform teams, these files are copy-pasted across hundreds of repos. A broken dependabot config creates a *false sense of security*: the repo looks "covered" but updates never arrive.

## Ecosystem Scan (live GitHub signals)

Live GitHub searches performed on 2026-12-22:

- `gh search repos "dependabot config linter cli offline"` → no relevant mature CLI tools surfaced.
- `gh search repos "dependabot config validator"` → `jsoehner/jsi-depend-manager` (0 stars, Python action, remediation-focused; not a deterministic offline conformance oracle with SARIF).
- `gh search issues "dependabot.yml misconfiguration"` → real-world misconfiguration incidents exist (e.g. broken directory references causing Dependabot to ignore paths). This confirms the footgun is not hypothetical.
- `dependabot/dependabot-core` (core engine, ~5.9k stars) contains the canonical behavior but is a large Ruby service; it is not a lightweight offline policy gate you can drop into CI.

Adjacent space in the Baysöz Labs portfolio already covers GitHub Actions security (`pwnwitness`, `baysoz-ghaperms`, `baysoz-cachelint`, `baysoz-oidclattice`, `baysoz-checkalign`, `baysoz-wfcontract`). Dependabot configuration is the missing supply-chain sibling: it controls *how* dependency updates flow, while Actions tools control *how* workflows run.

## Why This Is Genuinely Needed

1. **Offline / zero-trust CI gate**: teams need a deterministic check that does not call GitHub APIs, does not require tokens, and does not mutate repos.
2. **Shift-left**: catch broken configs in PRs before merge, not after Dependabot silently stops.
3. **Security signal**: flag `insecure-external-code-execution: allow` and PR-limit=0 as explicit risk decisions.
4. **SARIF output**: lets platform teams wire findings into GitHub code scanning / CI annotations with the same format as other Baysöz Labs oracles.
5. **Composable**: a small CLI/library that can be used in pre-commit, CI, or fleet audits.

## Target Users

- Platform/DevOps engineers maintaining org-wide dependency-update policy.
- Security teams auditing supply-chain automation posture.
- Repo maintainers who want a fast "is my dependabot.yml real?" check.

## Differentiation

| Dimension | baysoz-depguard | Ad-hoc YAML lint | dependabot-core |
|---|---|---|---|
| Offline | yes | yes | no (service) |
| Dependabot-specific rules | yes (30+ rules) | no | implicit |
| Duplicate-block detection | yes | no | runtime only |
| Security footguns | yes | no | no |
| SARIF 2.1.0 | yes | no | no |
| Multi-ecosystem-group checks | yes | no | implicit |
| Zero heavy services | yes | yes | no |

## Scope (v0.1.0)

- Parse and validate `.github/dependabot.yml` (v2).
- Validate top-level shape, ecosystems, directories, schedules (including cron), registries, groups, allow/ignore, cooldown, commit-message, labels/reviewers/assignees, rebase/versioning strategies, and security-sensitive knobs.
- Detect duplicate update blocks (ecosystem + directory + target-branch).
- Emit text / JSON / SARIF 2.1.0.
- Deterministic exit codes for CI (`--fail-on error|warning|never`).

## Non-Goals

- No GitHub API calls, no live Dependabot run inspection.
- No auto-fix / rewriting (keeps the oracle pure and auditable).
- No network access.

## Risk & Ethics

The tool is defensive: it validates configuration and highlights risky settings. It does not generate exploit payloads or interact with live systems. It is safe to run in CI on untrusted PRs because it only reads the specified file.

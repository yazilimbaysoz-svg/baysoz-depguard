# Plan — baysoz-depguard

**Owner:** Baysöz Labs (baysozlabs@proton.me)

## v0.1.0 (delivered)

- [x] Offline YAML loader with safe parsing and clear input errors.
- [x] Rule engine for Dependabot v2 config conformance.
- [x] Duplicate update-block detection (ecosystem + directory + target-branch).
- [x] Schedule validation including cron 5-field sanity.
- [x] Registry reference integrity checks.
- [x] Group/allow/ignore/cooldown/commit-message validation.
- [x] Security footgun flags (`insecure-external-code-execution: allow`, PR limit 0).
- [x] Text, JSON, SARIF 2.1.0 reporters.
- [x] CLI with deterministic exit codes (`--fail-on`).
- [x] Pytest suite, ruff, semgrep, GitHub Actions CI.
- [x] Full docs and Baysöz Labs attribution.

## v0.2.0 (next)

- [ ] Line-number aware findings (ruamel.yaml or yaml node positions) for precise SARIF regions.
- [ ] Optional policy profiles (e.g. `--policy strict` to fail on warning-level footguns).
- [ ] Directory existence hint mode (optional, when run inside a repo).
- [ ] Validate `groups`/`allow`/`ignore` `dependency-name` patterns for obvious empties.
- [ ] JSON Schema export for IDE integration.

## v0.3.0

- [ ] Multi-file audit (`depguard audit .github/dependabot.yml other.yml`).
- [ ] Baseline/suppressions file for managed rollouts.
- [ ] GitHub Action wrapper (composite) publishing SARIF.

## Quality Bar

- No network calls.
- No secrets required.
- Deterministic output for identical inputs.
- Every release passes pytest, ruff (E,F,W,S,B), and semgrep p/default with zero findings.

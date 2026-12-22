# Changelog

All notable changes to `baysoz-depguard` are documented in this file.

Maintained by **Baysöz Labs** (baysozlabs@proton.me).

## [0.1.0] - 2026-12-22

### Added
- Initial release of `baysoz-depguard`, an offline Dependabot v2 configuration conformance oracle.
- Rule engine covering structure, ecosystems, schedules (including cron), registries, groups, allow/ignore, cooldown, commit-message, and security footguns.
- Duplicate update-block detection (ecosystem + directory + target-branch).
- Reporters: text, JSON, SARIF 2.1.0.
- CLI: `depguard audit` with `--format`, `--fail-on`, and `--output`.
- Deterministic exit codes for CI (0 pass, 1 policy fail, 2 input error).
- Test suite, ruff configuration, semgrep-compatible clean code, and GitHub Actions CI.
- Documentation: MARKET_RESEARCH, ARCHITECTURE, PLAN, SECURITY, README.

### Security
- YAML parsing uses `safe_load` only.
- No network access, no subprocess execution, no secret handling.

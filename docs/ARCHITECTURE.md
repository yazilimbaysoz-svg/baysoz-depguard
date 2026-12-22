# Architecture — baysoz-depguard

**Product:** baysoz-depguard  
**Owner:** Baysöz Labs (baysozlabs@proton.me)

## Overview

`baysoz-depguard` is an offline, deterministic oracle that audits GitHub Dependabot v2 configuration files (`dependabot.yml`). It is a small Python 3.13+ CLI/library with zero network access and zero heavy services.

```
dependabot.yml
      |
      v
 [loader.py]  -- safe YAML parse + input guards
      |
      v
 [rules.py]   -- deterministic rule engine (DPGxxx)
      |
      v
 [model.py]   -- Finding dataclass (rule_id, severity, message, evidence)
      |
      v
 [reporter.py] -- text / JSON / SARIF 2.1.0 renderers
      |
      v
 [cli.py]     -- argparse CLI: `depguard audit ...`
```

## Modules

### `model.py`
- Defines `Finding` (frozen dataclass) with: `rule_id`, `severity`, `message`, `path`, `line`, `evidence`.
- Severity levels: `error`, `warning`, `note`.
- Stable `to_dict()` for JSON/SARIF pipelines.

### `loader.py`
- Reads a file from disk (UTF-8).
- Parses with `yaml.safe_load`.
- Rejects missing/empty/unreadable/non-YAML inputs as `LoadError` (mapped to CLI exit code 2).
- No network, no file traversal beyond the explicit path.

### `rules.py`
- Pure function `evaluate(config, *, path) -> list[Finding]`.
- No I/O, no mutation of input.
- Implements rule families:
  - **DPG001-009**: document/top-level shape (`version==2`, `updates` list, known keys, multi-ecosystem-groups).
  - **DPG010-017**: update-entry shape (ecosystem, directory/directories, duplicate detection).
  - **DPG020-026**: schedule validation (interval/day/time/timezone/cron 5-field sanity).
  - **DPG030-031**: registry reference integrity.
  - **DPG040-044**: group schema and enum validation.
  - **DPG050-055**: allow/ignore schema and enum validation.
  - **DPG060-073**: misc footguns (rebase/versioning, PR limit, commit-message, cooldown, labels/reviewers/assignees, insecure-external-code-execution, target-branch).

### `reporter.py`
- `render_text`: human one-line-per-finding + summary.
- `render_json`: machine payload with tool metadata, summary, and findings.
- `render_sarif`: SARIF 2.1.0 with `tool.driver` (name/version/organization/informationUri/rules) and one result per finding.
- Source path is carried through as the SARIF artifact URI.

### `cli.py`
- `depguard --version` prints version + Baysöz Labs attribution.
- `depguard audit <file> [--format text|json|sarif] [--fail-on error|warning|never] [-o FILE]`.
- Exit codes: `0` pass, `1` policy failure (per `--fail-on`), `2` input/usage error.
- Default target: `.github/dependabot.yml`.

## Data Flow

1. CLI resolves args and calls `load_config`.
2. Loader returns parsed Python object (or raises `LoadError`).
3. `evaluate` walks the object and emits `Finding`s.
4. Reporter renders the chosen format.
5. CLI writes to stdout or `--output` file and exits with deterministic code.

## Trust Boundaries

- **Input is untrusted**: YAML comes from PRs. We use `safe_load` (no object constructors) and treat unexpected types as findings/errors, not crashes.
- **No execution**: no shelling out, no templating, no network.
- **No secrets**: the tool never asks for tokens and does not read environment secrets.

## Determinism

- Same input => same findings and same output (modulo file path argument).
- Findings are sorted before rendering (path, rule_id, severity, message).
- SARIF rule list is derived from observed findings in stable first-seen order.

## Extensibility

- New rules: add a `_validate_*` function and call it from `evaluate`/`_rule_entry`.
- New formats: add a renderer function and wire a CLI choice.
- Library use: `from baysoz_depguard.rules import evaluate; from baysoz_depguard.loader import load_config`.

## Quality Gates

- `pytest -q` for unit/CLI coverage.
- `ruff check --select E,F,W,S,B .` for lint/bug/security-style Python rules.
- `semgrep --config p/default --error .` for static security patterns.
- CI runs on push/PR via GitHub Actions.

## Attribution

Built by Baysöz Labs (baysozlabs@proton.me). See LICENSE and pyproject metadata.

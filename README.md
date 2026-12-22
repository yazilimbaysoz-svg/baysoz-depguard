# baysoz-depguard

[![CI](https://github.com/yazilimbaysoz-svg/baysoz-depguard/actions/workflows/ci.yml/badge.svg)](https://github.com/yazilimbaysoz-svg/baysoz-depguard/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.13%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![SARIF](https://img.shields.io/badge/output-SARIF%202.1.0-0a7ea4)](https://sarifweb.azurewebsites.net/)

Offline Dependabot `dependabot.yml` conformance and footgun oracle with deterministic CI gates.

Built by **Baysöz Labs** (baysozlabs@proton.me).

## Why

Dependabot configs fail quietly. A typo in `package-ecosystem`, a missing `/` in `directory`, a duplicate update block, a dangling `registries` reference, or `open-pull-requests-limit: 0` can leave a repo looking protected while updates never happen. `baysoz-depguard` catches these problems offline before merge.

It also flags risky settings such as `insecure-external-code-execution: allow`.

## Features

- Offline, deterministic audits — no GitHub API, no tokens, no network.
- Validates Dependabot v2 structure, ecosystems, schedules (including cron), registries, groups, allow/ignore, cooldown, commit messages, and more.
- Detects duplicate update blocks (ecosystem + directory + target-branch).
- Security footgun warnings (insecure external code execution, PR limit 0).
- Output formats: `text`, `json`, `sarif` (SARIF 2.1.0).
- CI-friendly exit codes with `--fail-on error|warning|never`.
- Python 3.13+ library and CLI.

## Install

```bash
uv venv
uv pip install -e .
```

Or with pip:

```bash
pip install -e .
```

## Usage

Audit the default `.github/dependabot.yml`:

```bash
depguard audit
```

Audit a specific file:

```bash
depguard audit path/to/dependabot.yml
```

JSON output:

```bash
depguard audit .github/dependabot.yml --format json
```

SARIF for CI/code scanning:

```bash
depguard audit .github/dependabot.yml --format sarif --output depguard.sarif
```

Fail the build on warnings too:

```bash
depguard audit .github/dependabot.yml --fail-on warning
```

Show version / attribution:

```bash
depguard --version
```

## Real CLI Output

```text
$ depguard --version
baysoz-depguard 0.1.0 — by Baysöz Labs <baysozlabs@proton.me>
```

```text
$ depguard audit /tmp/depguard-cases/bad.yml
depguard: FAIL /tmp/depguard-cases/bad.yml (errors=8, warnings=1, notes=0, total=9)
[ERROR] DPG003 /tmp/depguard-cases/bad.yml: Top-level 'version' must be 2.
[ERROR] DPG012 /tmp/depguard-cases/bad.yml: updates[0]: unknown package-ecosystem 'npn'.
[ERROR] DPG015 /tmp/depguard-cases/bad.yml: updates[0]: 'directory' must start with '/'.
[ERROR] DPG017 /tmp/depguard-cases/bad.yml: updates[2]: duplicate update block for ecosystem='npm' directory='/src' target-branch=''.
[ERROR] DPG021 /tmp/depguard-cases/bad.yml: updates[0]: schedule.interval must be one of ['cron', 'daily', 'monthly', 'quarterly', 'semiannually', 'weekly', 'yearly'].
[ERROR] DPG026 /tmp/depguard-cases/bad.yml: updates[0]: schedule.time must be in 'HH:MM' format.
[ERROR] DPG031 /tmp/depguard-cases/bad.yml: updates[0]: references undefined registry 'internal-npm'.
[ERROR] DPG062 /tmp/depguard-cases/bad.yml: updates[0]: open-pull-requests-limit must be a non-negative integer.
[WARNING] DPG072 /tmp/depguard-cases/bad.yml: updates[1]: insecure-external-code-execution is 'allow'; this permits untrusted code execution during updates.
```

```text
$ depguard audit /tmp/depguard-cases/good.yml --format json
{
  "tool": "baysoz-depguard",
  "version": "0.1.0",
  "author": "Baysöz Labs",
  "email": "baysozlabs@proton.me",
  "source": "/tmp/depguard-cases/good.yml",
  "ok": true,
  "summary": {
    "total": 0,
    "error": 0,
    "warning": 0,
    "note": 0
  },
  "findings": []
}
```

## Architecture

```mermaid
flowchart LR
    A[dependabot.yml] --> B[loader.py\nsafe_load + input guards]
    B --> C[rules.py\nDPG rule engine]
    C --> D[model.py\nFinding]
    D --> E[reporter.py]
    E --> F[text]
    E --> G[JSON]
    E --> H[SARIF 2.1.0]
    C --> I[CLI exit code\n0 pass / 1 fail / 2 input error]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for details.

## Rule Highlights

| Rule | Severity | What it catches |
|---|---|---|
| DPG003 | error | Missing/wrong `version` (must be 2) |
| DPG012 | error | Unknown `package-ecosystem` |
| DPG013/014/015 | error | Missing/invalid/conflicting directory fields |
| DPG017 | error | Duplicate update block (same ecosystem+directory+target-branch) |
| DPG021-026 | error | Invalid schedule interval/day/time/cron |
| DPG031 | error | Registry reference not defined |
| DPG044/052/055 | error | Invalid update-types / dependency-type enums |
| DPG062A | warning | `open-pull-requests-limit: 0` disables updates |
| DPG072 | warning | `insecure-external-code-execution: allow` |

## Development

```bash
uv venv
uv pip install -e .
uv pip install pytest ruff
uv run pytest -q
uv run ruff check --select E,F,W,S,B .
semgrep --config p/default --error .
```

## Docs

- [Market Research](docs/MARKET_RESEARCH.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Plan](PLAN.md)
- [Security](SECURITY.md)
- [Changelog](CHANGELOG.md)

## License

MIT — see [LICENSE](LICENSE).

## Attribution

Built by **Baysöz Labs** (baysozlabs@proton.me).  
`depguard --version` and all report metadata include this attribution.

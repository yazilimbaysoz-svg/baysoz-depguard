# Security Policy — baysoz-depguard

**Maintained by:** Baysöz Labs (baysozlabs@proton.me)

## Scope

`baysoz-depguard` is an offline CLI/library that parses and validates Dependabot YAML configuration files. It is designed to run in CI on untrusted pull requests.

## Security Model

- **No network access.** The tool does not make HTTP requests, does not call GitHub APIs, and does not resolve registries.
- **No code execution from input.** YAML is parsed with `yaml.safe_load` (no arbitrary object constructors).
- **No secret collection.** The tool does not read environment variables for tokens and does not transmit data.
- **No shell execution.** The tool does not invoke subprocesses.
- **Bounded behavior.** Input is a single local file path provided by the operator.

## Threats Considered

| Threat | Mitigation |
|---|---|
| Malicious YAML object tags | `yaml.safe_load` only |
| Path confusion | explicit file argument; no directory traversal logic |
| Denial via huge file | OS/file-system bounded; normal CI size limits apply |
| Sensitive data leakage in output | output contains only rule findings and the source path given by the user |
| Supply-chain risk in dependencies | minimal runtime deps (`PyYAML` only); CI runs ruff+semgrep+pytest |

## Reporting a Vulnerability

Please report security issues privately to **Baysöz Labs** at **baysozlabs@proton.me**.

Include:
- affected version (`depguard --version`)
- reproduction input (sanitized)
- impact assessment
- suggested fix if available

We will acknowledge reports and work on a fix. Please do not open public issues for undisclosed vulnerabilities.

## Supported Versions

| Version | Supported |
|---|---|
| 0.1.x | yes |

## Secure Use Recommendations

- Run in CI with least-privilege permissions (no secrets required).
- Pin the package version in CI.
- Treat `error` findings as merge-blocking; review `warning` findings (especially `DPG072` insecure external code execution).
- Keep `insecure-external-code-execution` as `deny` unless you fully trust the update ecosystem and manifests.

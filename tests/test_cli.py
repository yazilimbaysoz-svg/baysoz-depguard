import json
import subprocess
import sys
from pathlib import Path


def run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        [sys.executable, "-m", "baysoz_depguard", *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
    )


def test_version_flag():
    r = run("--version")
    assert r.returncode == 0
    assert "baysoz-depguard" in r.stdout
    assert "Baysöz Labs" in r.stdout
    assert "baysozlabs@proton.me" in r.stdout


def test_help_mentions_baysoz():
    r = run("--help")
    assert r.returncode == 0
    assert "Baysöz Labs" in r.stdout
    assert "baysozlabs@proton.me" in r.stdout


def test_audit_clean_file(tmp_path: Path):
    p = tmp_path / "dependabot.yml"
    p.write_text(
        "version: 2\n"
        "updates:\n"
        "  - package-ecosystem: npm\n"
        "    directory: /\n"
        "    schedule:\n"
        "      interval: weekly\n",
        encoding="utf-8",
    )
    r = run("audit", str(p))
    assert r.returncode == 0
    assert "PASS" in r.stdout


def test_audit_bad_file_fails(tmp_path: Path):
    p = tmp_path / "dependabot.yml"
    p.write_text("version: 1\nupdates: []\n", encoding="utf-8")
    r = run("audit", str(p))
    assert r.returncode == 1
    assert "FAIL" in r.stdout
    assert "DPG003" in r.stdout


def test_audit_json_output(tmp_path: Path):
    p = tmp_path / "dependabot.yml"
    p.write_text("version: 2\nupdates: []\n", encoding="utf-8")
    r = run("audit", str(p), "--format", "json", "--fail-on", "never")
    assert r.returncode == 0
    data = json.loads(r.stdout)
    assert data["tool"] == "baysoz-depguard"
    assert data["author"] == "Baysöz Labs"
    assert data["email"] == "baysozlabs@proton.me"
    assert data["summary"]["warning"] >= 1


def test_audit_sarif_output(tmp_path: Path):
    p = tmp_path / "dependabot.yml"
    p.write_text(
        "version: 2\n"
        "updates:\n"
        "  - package-ecosystem: nope\n"
        "    directory: /\n"
        "    schedule:\n"
        "      interval: daily\n",
        encoding="utf-8",
    )
    r = run("audit", str(p), "--format", "sarif", "--fail-on", "never")
    assert r.returncode == 0
    data = json.loads(r.stdout)
    assert data["version"] == "2.1.0"
    run0 = data["runs"][0]
    assert run0["tool"]["driver"]["name"] == "baysoz-depguard"
    assert run0["tool"]["driver"]["organization"] == "Baysöz Labs"
    assert len(run0["results"]) >= 1


def test_audit_fail_on_warning(tmp_path: Path):
    p = tmp_path / "dependabot.yml"
    p.write_text("version: 2\nupdates: []\n", encoding="utf-8")
    r = run("audit", str(p), "--fail-on", "warning")
    assert r.returncode == 1


def test_missing_file_returns_input_error(tmp_path: Path):
    r = run("audit", str(tmp_path / "nope.yml"))
    assert r.returncode == 2
    assert "input error" in r.stderr.lower()


def test_output_to_file(tmp_path: Path):
    p = tmp_path / "dependabot.yml"
    p.write_text("version: 2\nupdates: []\n", encoding="utf-8")
    out = tmp_path / "report.json"
    r = run("audit", str(p), "--format", "json", "--output", str(out), "--fail-on", "never")
    assert r.returncode == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["source"].endswith("dependabot.yml")

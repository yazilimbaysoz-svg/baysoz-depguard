import pytest
from baysoz_depguard.loader import load_config, LoadError


def test_load_missing_file(tmp_path):
    with pytest.raises(LoadError, match="File not found"):
        load_config(tmp_path / "missing.yml")


def test_load_empty_file(tmp_path):
    p = tmp_path / "d.yml"
    p.write_text("   \n", encoding="utf-8")
    with pytest.raises(LoadError, match="empty"):
        load_config(p)


def test_load_invalid_yaml(tmp_path):
    p = tmp_path / "d.yml"
    p.write_text(":\n  - [", encoding="utf-8")
    with pytest.raises(LoadError, match="YAML parse error"):
        load_config(p)


def test_load_valid_yaml(tmp_path):
    p = tmp_path / "d.yml"
    p.write_text("version: 2\nupdates: []\n", encoding="utf-8")
    data = load_config(p)
    assert data["version"] == 2

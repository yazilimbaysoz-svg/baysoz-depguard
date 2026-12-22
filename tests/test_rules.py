from baysoz_depguard.rules import evaluate


def test_valid_minimal_config():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "weekly"},
            }
        ],
    }
    findings = evaluate(cfg)
    assert not any(f.severity == "error" for f in findings)


def test_missing_version():
    cfg = {"updates": []}
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG003" for f in findings)


def test_wrong_version():
    cfg = {"version": 1, "updates": []}
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG003" and "must be 2" in f.message for f in findings)


def test_missing_updates():
    cfg = {"version": 2}
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG004" for f in findings)


def test_updates_not_list():
    cfg = {"version": 2, "updates": {}}
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG004" for f in findings)


def test_empty_updates_warns():
    cfg = {"version": 2, "updates": []}
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG005" and f.severity == "warning" for f in findings)


def test_unknown_top_level_key():
    cfg = {"version": 2, "updates": [], "foo": 1}
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG006" and "foo" in f.message for f in findings)


def test_unknown_ecosystem():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "madeup",
                "directory": "/",
                "schedule": {"interval": "daily"},
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG012" for f in findings)


def test_missing_directory():
    cfg = {
        "version": 2,
        "updates": [{"package-ecosystem": "npm", "schedule": {"interval": "daily"}}],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG013" for f in findings)


def test_directory_and_directories_mutually_exclusive():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "directories": ["/a"],
                "schedule": {"interval": "daily"},
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG014" for f in findings)


def test_directory_must_start_with_slash():
    cfg = {
        "version": 2,
        "updates": [
            {"package-ecosystem": "npm", "directory": "src", "schedule": {"interval": "daily"}}
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG015" for f in findings)


def test_missing_schedule():
    cfg = {"version": 2, "updates": [{"package-ecosystem": "npm", "directory": "/"}]}
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG016" for f in findings)


def test_duplicate_update_block():
    cfg = {
        "version": 2,
        "updates": [
            {"package-ecosystem": "npm", "directory": "/", "schedule": {"interval": "daily"}},
            {"package-ecosystem": "npm", "directory": "/", "schedule": {"interval": "weekly"}},
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG017" for f in findings)


def test_duplicate_allowed_when_target_branch_differs():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "target-branch": "main",
            },
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "target-branch": "v2",
            },
        ],
    }
    findings = evaluate(cfg)
    assert not any(f.rule_id == "DPG017" for f in findings)


def test_invalid_schedule_interval():
    cfg = {
        "version": 2,
        "updates": [
            {"package-ecosystem": "npm", "directory": "/", "schedule": {"interval": "hourly"}}
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG021" for f in findings)


def test_cron_requires_cronjob():
    cfg = {
        "version": 2,
        "updates": [
            {"package-ecosystem": "npm", "directory": "/", "schedule": {"interval": "cron"}}
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG023" for f in findings)


def test_cronjob_field_count():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "cron", "cronjob": "0 9 * *"},
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG024" for f in findings)


def test_valid_cron_schedule():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {
                    "interval": "cron",
                    "cronjob": "0 9 * * MON",
                    "timezone": "Australia/Sydney",
                },
            }
        ],
    }
    findings = evaluate(cfg)
    assert not any(f.severity == "error" for f in findings)


def test_invalid_time_format():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily", "time": "9:00"},
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG026" for f in findings)


def test_undefined_registry_reference():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "registries": ["my-reg"],
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG031" for f in findings)


def test_defined_registry_reference_ok():
    cfg = {
        "version": 2,
        "registries": {
            "my-reg": {
                "type": "npm-registry",
                "url": "https://example.com",
                "token": "${{secrets.T}}",
            }
        },
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "registries": ["my-reg"],
            }
        ],
    }
    findings = evaluate(cfg)
    assert not any(f.rule_id == "DPG031" for f in findings)


def test_invalid_group_update_type():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "groups": {"deps": {"patterns": ["*"], "update-types": ["banana"]}},
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG044" for f in findings)


def test_insecure_external_code_execution_allow_warns():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "bundler",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "insecure-external-code-execution": "allow",
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG072" and f.severity == "warning" for f in findings)


def test_open_pr_limit_zero_warns():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "open-pull-requests-limit": 0,
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG062A" for f in findings)


def test_open_pr_limit_negative_errors():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "open-pull-requests-limit": -1,
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG062" for f in findings)


def test_cooldown_default_days_invalid():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "cooldown": {"default-days": 0},
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG067" for f in findings)


def test_multi_ecosystem_group_missing_schedule():
    cfg = {
        "version": 2,
        "multi-ecosystem-groups": {"infra": {"identifiers": ["docker"]}},
        "updates": [
            {
                "package-ecosystem": "docker",
                "directory": "/",
                "patterns": ["nginx"],
                "multi-ecosystem-group": "infra",
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG009" for f in findings)


def test_multi_ecosystem_group_declared_but_unused_warns():
    cfg = {
        "version": 2,
        "multi-ecosystem-groups": {"infra": {"schedule": {"interval": "weekly"}}},
        "updates": [
            {"package-ecosystem": "npm", "directory": "/", "schedule": {"interval": "weekly"}}
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG009A" for f in findings)


def test_valid_multi_ecosystem_group():
    cfg = {
        "version": 2,
        "multi-ecosystem-groups": {"infra": {"schedule": {"interval": "weekly"}}},
        "updates": [
            {
                "package-ecosystem": "docker",
                "directory": "/",
                "multi-ecosystem-group": "infra",
                "patterns": ["nginx"],
            }
        ],
    }
    findings = evaluate(cfg)
    assert not any(f.rule_id in {"DPG009", "DPG016"} and f.severity == "error" for f in findings)


def test_non_mapping_document():
    findings = evaluate(["not", "a", "mapping"])
    assert any(f.rule_id == "DPG001" for f in findings)


def test_commit_message_prefix_too_long():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "commit-message": {"prefix": "x" * 51},
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG065" for f in findings)


def test_allow_invalid_dep_type():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "allow": [{"dependency-type": "banana"}],
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG052" for f in findings)


def test_ignore_invalid_shape():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "npm",
                "directory": "/",
                "schedule": {"interval": "daily"},
                "ignore": "nope",
            }
        ],
    }
    findings = evaluate(cfg)
    assert any(f.rule_id == "DPG053" for f in findings)


def test_valid_directories_list():
    cfg = {
        "version": 2,
        "updates": [
            {
                "package-ecosystem": "bundler",
                "directories": ["/", "/updater"],
                "schedule": {"interval": "weekly"},
            }
        ],
    }
    findings = evaluate(cfg)
    assert not any(f.severity == "error" for f in findings)

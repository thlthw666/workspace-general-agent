#!/usr/bin/env python3
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from scripts.check_feishu_binding_guard import audit_feishu_bindings


def make_cfg(bindings: list[dict]) -> dict:
    return {
        "channels": {
            "feishu": {
                "accounts": {
                    "main": {"appId": "a"},
                    "writer-agent": {"appId": "b"},
                }
            }
        },
        "bindings": bindings,
    }


def test_missing_binding_fails() -> None:
    report = audit_feishu_bindings(make_cfg([
        {"agentId": "general-agent", "match": {"channel": "feishu", "accountId": "main"}}
    ]))
    assert report["summary"]["fail"] == 1, report
    assert report["missing_accounts"] == ["writer-agent"], report


def test_all_accounts_bound_pass() -> None:
    report = audit_feishu_bindings(make_cfg([
        {"agentId": "general-agent", "match": {"channel": "feishu", "accountId": "main"}},
        {"agentId": "writer-agent", "match": {"channel": "feishu", "accountId": "writer-agent"}},
    ]))
    assert report["summary"]["fail"] == 0, report
    assert report["missing_accounts"] == [], report


def test_cli_strict_returns_nonzero_on_missing() -> None:
    cfg = make_cfg([
        {"agentId": "general-agent", "match": {"channel": "feishu", "accountId": "main"}}
    ])
    with tempfile.TemporaryDirectory() as td:
        cfg_path = Path(td) / "openclaw.json"
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2))
        exit_code = __import__('os').system(
            f'python3 /root/.openclaw/workspace-general-agent/scripts/check_feishu_binding_guard.py --config {cfg_path} --strict > /tmp/feishu-binding-guard.out 2>&1'
        )
        assert exit_code != 0, Path('/tmp/feishu-binding-guard.out').read_text()


if __name__ == "__main__":
    test_missing_binding_fails()
    test_all_accounts_bound_pass()
    test_cli_strict_returns_nonzero_on_missing()
    print("PASS test_feishu_binding_guard")

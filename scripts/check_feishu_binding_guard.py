#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _is_real_feishu_account(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    configured = bool(value.get("appId") and value.get("appSecret"))
    enabled = bool(value.get("enabled", configured))
    return configured and enabled


def _feishu_accounts(cfg: dict[str, Any]) -> list[str]:
    accounts = cfg.get("channels", {}).get("feishu", {}).get("accounts", {}) or {}
    return sorted(name for name, value in accounts.items() if _is_real_feishu_account(value))


def _feishu_bound_accounts(cfg: dict[str, Any]) -> set[str]:
    bound: set[str] = set()
    for binding in cfg.get("bindings", []) or []:
        if not isinstance(binding, dict):
            continue
        match = binding.get("match", {}) or {}
        if match.get("channel") != "feishu":
            continue
        account_id = match.get("accountId")
        if isinstance(account_id, str) and account_id and account_id != "*":
            bound.add(account_id)
    return bound


def audit_feishu_bindings(cfg: dict[str, Any]) -> dict[str, Any]:
    accounts = _feishu_accounts(cfg)
    bound_accounts = _feishu_bound_accounts(cfg)
    missing_accounts = sorted(account for account in accounts if account not in bound_accounts)
    return {
        "accounts": accounts,
        "bound_accounts": sorted(bound_accounts),
        "missing_accounts": missing_accounts,
        "summary": {
            "total_accounts": len(accounts),
            "bound": len(accounts) - len(missing_accounts),
            "fail": len(missing_accounts),
        },
    }


def print_plain(report: dict[str, Any]) -> None:
    summary = report["summary"]
    print(
        f"Feishu binding guard: total={summary['total_accounts']} bound={summary['bound']} fail={summary['fail']}"
    )
    if report["missing_accounts"]:
        print("Missing root bindings:")
        for account in report["missing_accounts"]:
            print(f"- {account}")
    else:
        print("All Feishu accounts have explicit root bindings.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check that every Feishu account has an explicit root binding.")
    parser.add_argument("--config", default="/root/.openclaw/openclaw.json")
    parser.add_argument("--json", action="store_true", help="print JSON report")
    parser.add_argument("--strict", action="store_true", help="exit non-zero if any account is missing a root binding")
    args = parser.parse_args()

    cfg = json.loads(Path(args.config).read_text())
    report = audit_feishu_bindings(cfg)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_plain(report)

    return 1 if args.strict and report["summary"]["fail"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())

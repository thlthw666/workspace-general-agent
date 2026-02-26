#!/usr/bin/env python3
"""Skill Graph 审计 -> 自动整改工单同步器。

功能：
1. 读取最新 auditor 报告（audit-*.json）
2. 将 warning/critical 项同步为整改工单（JSON）
3. 输出可读看板（Markdown）
4. 追加历史快照（JSONL）
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Tuple

ASIA_SHANGHAI_OFFSET = "+08:00"
CLOSED_STATUSES = {"done", "resolved", "resolved-auto", "closed", "ignored"}


@dataclass
class Paths:
    reports_dir: str
    out_json: str
    out_md: str
    history_jsonl: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Skill Graph 审计自动整改工单同步")
    parser.add_argument(
        "--reports-dir",
        default="/root/.openclaw/skills/skill-graph-auditor/reports",
        help="skill-graph-auditor reports 目录",
    )
    parser.add_argument(
        "--out-json",
        default="tasks/skill-graph-remediation-tickets.json",
        help="工单 JSON 输出路径",
    )
    parser.add_argument(
        "--out-md",
        default="tasks/skill-graph-remediation-board.md",
        help="工单 Markdown 看板输出路径",
    )
    parser.add_argument(
        "--history-jsonl",
        default="logs/skill-graph-remediation-history.jsonl",
        help="历史快照 JSONL 输出路径",
    )
    return parser.parse_args()


def ensure_parent(path: str) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)


def load_json(path: str, default: Any) -> Any:
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data: Any) -> None:
    ensure_parent(path)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def latest_audit_report(reports_dir: str) -> Tuple[str, str]:
    pattern = os.path.join(reports_dir, "audit-*.json")
    files = sorted(glob.glob(pattern))
    if not files:
        raise FileNotFoundError(f"未找到审计报告: {pattern}")
    latest = max(files, key=os.path.getmtime)

    # 文件名示例: audit-2026-02-26_030010.json
    match = re.search(r"audit-(\d{4}-\d{2}-\d{2})_(\d{6})\.json$", os.path.basename(latest))
    if match:
        date_part, time_part = match.groups()
        report_ts = f"{date_part}T{time_part[0:2]}:{time_part[2:4]}:{time_part[4:6]}{ASIA_SHANGHAI_OFFSET}"
    else:
        report_ts = datetime.now().strftime("%Y-%m-%dT%H:%M:%S") + ASIA_SHANGHAI_OFFSET

    return latest, report_ts


def ticket_id(skill: str) -> str:
    return f"SGR-{skill.replace('_', '-')}"


def priority_from_level(level: str) -> str:
    return "P1" if level == "critical" else "P2"


def default_actions(level: str) -> List[str]:
    if level == "critical":
        return [
            "确认是否存在重复技能；若重复，保留一份并删除冗余副本。",
            "执行 fragmenter 拆分超长 SKILL.md 到 references/。",
            "补齐 references/* 的 YAML frontmatter + description（语义化一句话）。",
            "执行 validator 验证索引表、碎片覆盖和 YAML 完整性。",
        ]
    return [
        "创建 references/ 并拆出示例与长段说明，控制 SKILL.md 体积。",
        "补充索引表（文档/描述/何时读取），减少全量加载。",
    ]


def normalize_issue_fingerprint(item: Dict[str, Any]) -> str:
    key = {
        "lines": item.get("lines"),
        "bytes": item.get("bytes"),
        "issues": sorted(item.get("issues", [])),
    }
    return json.dumps(key, ensure_ascii=False, sort_keys=True)


def sync_tickets(existing: List[Dict[str, Any]], offenders: List[Dict[str, Any]], report_path: str, report_ts: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    by_skill: Dict[str, Dict[str, Any]] = {t["skill"]: t for t in existing if t.get("skill")}
    seen_skills = {item["skill"] for item in offenders}

    created, updated, reopened, auto_resolved = [], [], [], []

    # 记录可能重复技能（同体积+同问题）
    fingerprint_map: Dict[str, List[str]] = {}
    for item in offenders:
        fp = normalize_issue_fingerprint(item)
        fingerprint_map.setdefault(fp, []).append(item["skill"])

    for item in offenders:
        skill = item["skill"]
        level = item["level"]
        existing_ticket = by_skill.get(skill)

        duplicate_candidates = []
        fp = normalize_issue_fingerprint(item)
        for other in fingerprint_map.get(fp, []):
            if other != skill:
                duplicate_candidates.append(other)

        if not existing_ticket:
            by_skill[skill] = {
                "ticket_id": ticket_id(skill),
                "skill": skill,
                "status": "open",
                "priority": priority_from_level(level),
                "severity": level,
                "owner": "",
                "first_seen": report_ts,
                "last_seen": report_ts,
                "occurrences": 1,
                "lines": item.get("lines"),
                "bytes": item.get("bytes"),
                "issues": item.get("issues", []),
                "suggestions": item.get("suggestions", []),
                "default_actions": default_actions(level),
                "possible_duplicate_with": duplicate_candidates,
                "last_report": report_path,
                "notes": "",
            }
            created.append(skill)
            continue

        prev_last_seen = existing_ticket.get("last_seen")
        if prev_last_seen != report_ts:
            existing_ticket["occurrences"] = int(existing_ticket.get("occurrences", 0) or 0) + 1

        if existing_ticket.get("status") in CLOSED_STATUSES:
            existing_ticket["status"] = "reopened"
            reopened.append(skill)
        else:
            updated.append(skill)

        existing_ticket.update(
            {
                "priority": priority_from_level(level),
                "severity": level,
                "last_seen": report_ts,
                "lines": item.get("lines"),
                "bytes": item.get("bytes"),
                "issues": item.get("issues", []),
                "suggestions": item.get("suggestions", []),
                "default_actions": default_actions(level),
                "possible_duplicate_with": duplicate_candidates,
                "last_report": report_path,
            }
        )
        existing_ticket.pop("resolved_at", None)

    # 自动关闭不再出现的问题
    for skill, ticket in by_skill.items():
        if skill in seen_skills:
            continue
        if ticket.get("status") in CLOSED_STATUSES:
            continue
        ticket["status"] = "resolved-auto"
        ticket["resolved_at"] = report_ts
        auto_resolved.append(skill)

    tickets = sorted(
        by_skill.values(),
        key=lambda t: (
            0 if t.get("priority") == "P1" else 1,
            t.get("skill", ""),
        ),
    )

    metrics = {
        "created": created,
        "updated": updated,
        "reopened": reopened,
        "auto_resolved": auto_resolved,
        "open_count": sum(1 for t in tickets if t.get("status") not in CLOSED_STATUSES),
        "critical_open": sum(
            1
            for t in tickets
            if t.get("status") not in CLOSED_STATUSES and t.get("severity") == "critical"
        ),
    }
    return tickets, metrics


def render_board(tickets: List[Dict[str, Any]], report_path: str, report_ts: str, metrics: Dict[str, Any]) -> str:
    open_tickets = [t for t in tickets if t.get("status") not in CLOSED_STATUSES]
    closed_tickets = [t for t in tickets if t.get("status") in CLOSED_STATUSES]

    lines: List[str] = []
    lines.append("# Skill Graph 自动整改工单看板")
    lines.append("")
    lines.append(f"- 最新审计报告: `{report_path}`")
    lines.append(f"- 审计时间: `{report_ts}`")
    lines.append(
        f"- 同步结果: 新增 {len(metrics['created'])} / 更新 {len(metrics['updated'])} / 重开 {len(metrics['reopened'])} / 自动关闭 {len(metrics['auto_resolved'])}"
    )
    lines.append("")

    lines.append("## 待处理工单")
    if not open_tickets:
        lines.append("- 当前无待处理工单。")
    else:
        for t in open_tickets:
            dup = (
                f"；疑似重复: {', '.join(t['possible_duplicate_with'])}"
                if t.get("possible_duplicate_with")
                else ""
            )
            lines.append(
                f"- [{t['priority']}] {t['ticket_id']} | `{t['skill']}` | {t['severity']} | status={t['status']} | 出现{t['occurrences']}次{dup}"
            )
            lines.append(f"  - 问题: {'；'.join(t.get('issues', [])) or '无'}")
            actions = t.get("default_actions", [])
            if actions:
                lines.append(f"  - 建议动作: {actions[0]}")

    lines.append("")
    lines.append("## 已关闭工单")
    if not closed_tickets:
        lines.append("- 暂无")
    else:
        for t in closed_tickets:
            resolved_at = t.get("resolved_at", "")
            extra = f" | resolved_at={resolved_at}" if resolved_at else ""
            lines.append(
                f"- {t['ticket_id']} | `{t['skill']}` | status={t['status']}{extra}"
            )

    lines.append("")
    lines.append("## 执行说明")
    lines.append("- 每日审计后运行本同步器，自动刷新工单状态。")
    lines.append("- 工单状态建议：open -> in_progress -> done（若问题复发会自动变为 reopened）。")
    lines.append("- 可在 JSON 工单中补充 owner/notes，不会被同步器覆盖。")
    lines.append("")
    return "\n".join(lines) + "\n"


def append_history(path: str, payload: Dict[str, Any]) -> None:
    ensure_parent(path)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")


def main() -> int:
    args = parse_args()
    paths = Paths(
        reports_dir=args.reports_dir,
        out_json=args.out_json,
        out_md=args.out_md,
        history_jsonl=args.history_jsonl,
    )

    report_path, report_ts = latest_audit_report(paths.reports_dir)
    report_data = load_json(report_path, [])

    offenders = [
        item
        for item in report_data
        if item.get("level") in {"warning", "critical"}
    ]

    existing = load_json(paths.out_json, [])
    if not isinstance(existing, list):
        existing = []

    tickets, metrics = sync_tickets(existing, offenders, report_path, report_ts)
    save_json(paths.out_json, tickets)

    board = render_board(tickets, report_path, report_ts, metrics)
    ensure_parent(paths.out_md)
    with open(paths.out_md, "w", encoding="utf-8") as f:
        f.write(board)

    append_history(
        paths.history_jsonl,
        {
            "ts": datetime.now().strftime("%Y-%m-%dT%H:%M:%S") + ASIA_SHANGHAI_OFFSET,
            "report_path": report_path,
            "report_ts": report_ts,
            "offenders": len(offenders),
            "open_count": metrics["open_count"],
            "critical_open": metrics["critical_open"],
            "created": metrics["created"],
            "updated": metrics["updated"],
            "reopened": metrics["reopened"],
            "auto_resolved": metrics["auto_resolved"],
        },
    )

    print(
        f"skill-graph ticket sync done | report={os.path.basename(report_path)} | offenders={len(offenders)} | open={metrics['open_count']} | critical_open={metrics['critical_open']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
Shared Soul Guard
- 初始化“共享灵魂”结构化模板
- 校验 shared-memory 是否只保留可复用结构化经验
- 检查禁止项：噪声对话、未验证猜测、高风险凭据
- 可选自动修复：records 缺字段时补齐（仅结构字段）
- 可选生成工单：把问题写入 JSON + Markdown
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Set, Tuple

BASE = Path("/root/.openclaw")
WORKSPACE = BASE / "workspace-general-agent"
SHARED_DIR = BASE / "shared-memory"
TEMPLATES_DIR = SHARED_DIR / "templates"
RECORDS_DIR = SHARED_DIR / "records"

LIFECYCLES = {"P0", "P1", "P2"}
CREDIBILITY = {"high", "medium", "low"}
REQUIRED_COMMON = ["id", "type", "title", "created_at", "source_agent"]
TYPE_REQUIRED = {
    "goal": ["task_goal", "constraints", "success_criteria"],
    "evidence": ["source", "timestamp", "credibility_level"],
    "failure": ["failure_reason", "fix_action", "recurrence_condition"],
    "memory": ["lifecycle", "summary", "promote_rule"],
}

FORBIDDEN_PATTERNS = [
    ("raw_chat_system", re.compile(r"(?im)^System:")),
    ("raw_chat_roles", re.compile(r"(?im)^(assistant|user):")),
    ("chat_metadata", re.compile(r"(?i)\b(message_id|sender_id|chat_id|conversation info)\b")),
    ("unverified_guess", re.compile(r"(?i)(未验证|未经验证|我猜|猜测|可能是但未证实)")),
    ("api_key_like", re.compile(r"(?i)(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|xox[baprs]-|tvly-[A-Za-z0-9\-]{10,})")),
    ("private_key", re.compile(r"-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----")),
]

SCHEMA_MD = """# Shared Soul Schema（共享灵魂契约）

目标：跨代理共享“可复用结构化经验”，而非原始聊天文本。

## 共享什么
- 统一目标模板：任务目标、约束、成功标准
- 统一证据模板：来源、时间戳、可信等级
- 统一失败模板：失败原因、修复动作、复发条件
- 统一记忆模板：P0/P1/P2 生命周期

## 不共享什么
- 原始噪声对话
- 未验证猜测
- 高风险操作凭据

## 使用方式
1. 在 `records/` 新建记录文件，按模板填写 frontmatter。
2. 运行 `python3 scripts/shared_soul_guard.py --strict --report logs/shared-soul-guard.json`。
3. 通过后再在跨代理流程中引用。
"""

TEMPLATE_FILES: Dict[Path, str] = {
    SHARED_DIR / "README-SHARED-SOUL.md": """# Shared Soul 快速说明

一句话：共享的是“可复用结构化经验”，不是“全部聊天文本”。

- 结构契约：见 `SHARED_SOUL_SCHEMA.md`
- 模板目录：`templates/`
- 记录目录：`records/`
""",
    SHARED_DIR / "SHARED_SOUL_SCHEMA.md": SCHEMA_MD,
    TEMPLATES_DIR / "goal-template.md": """---
id: goal-YYYYMMDD-001
type: goal
title: 示例目标记录
created_at: 2026-03-06T00:00:00+08:00
source_agent: workspace-general-agent
task_goal: 在72小时内完成共享灵魂落地
constraints:
  - 不泄露隐私
  - 必须可审计
success_criteria:
  - 模板齐全
  - 心跳可巡检
---

补充说明（可选）
""",
    TEMPLATES_DIR / "evidence-template.md": """---
id: evidence-YYYYMMDD-001
type: evidence
title: 示例证据记录
created_at: 2026-03-06T00:00:00+08:00
source_agent: workspace-general-agent
source: https://example.com
timestamp: 2026-03-06T00:00:00+08:00
credibility_level: high
---

证据摘要（可选）
""",
    TEMPLATES_DIR / "failure-template.md": """---
id: failure-YYYYMMDD-001
type: failure
title: 示例失败记录
created_at: 2026-03-06T00:00:00+08:00
source_agent: workspace-general-agent
failure_reason: API 限流导致任务失败
fix_action: 增加回退链与重试
recurrence_condition: 并发超阈值时会复发
---

细节（可选）
""",
    TEMPLATES_DIR / "memory-template.md": """---
id: memory-YYYYMMDD-001
type: memory
title: 示例共享记忆
created_at: 2026-03-06T00:00:00+08:00
source_agent: workspace-general-agent
lifecycle: P1
summary: 该规则适用于所有代理
promote_rule: 连续3次复用成功后可升级为长期基线
---

细节（可选）
""",
    RECORDS_DIR / "README.md": """# records

把跨代理可复用经验写在这里，严格按 templates 模板建档。
""",
}


@dataclass
class ValidationIssue:
    file: str
    rule: str
    detail: str


@dataclass
class ValidationReport:
    ok: bool = True
    initialized_files: List[str] = field(default_factory=list)
    auto_fixed_files: List[str] = field(default_factory=list)
    validated_files: int = 0
    issues: List[ValidationIssue] = field(default_factory=list)

    def add_issue(self, file: Path, rule: str, detail: str) -> None:
        self.ok = False
        self.issues.append(ValidationIssue(str(file), rule, detail))

    def add_fix(self, file: Path) -> None:
        f = str(file)
        if f not in self.auto_fixed_files:
            self.auto_fixed_files.append(f)

    def to_dict(self) -> Dict:
        return {
            "ok": self.ok,
            "initialized_files": self.initialized_files,
            "auto_fixed_files": self.auto_fixed_files,
            "validated_files": self.validated_files,
            "issues": [issue.__dict__ for issue in self.issues],
        }


def now_iso() -> str:
    return datetime.now().astimezone().replace(microsecond=0).isoformat()


def ensure_templates(force: bool, report: ValidationReport) -> None:
    SHARED_DIR.mkdir(parents=True, exist_ok=True)
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    RECORDS_DIR.mkdir(parents=True, exist_ok=True)

    for path, content in TEMPLATE_FILES.items():
        if force or not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content.strip() + "\n", encoding="utf-8")
            report.initialized_files.append(str(path))


def parse_frontmatter(text: str) -> Tuple[Set[str], Dict[str, str], int, int, List[str]]:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return set(), {}, -1, -1, lines

    keys: Set[str] = set()
    values: Dict[str, str] = {}
    end = -1

    for i in range(1, len(lines)):
        ln = lines[i]
        if ln.strip() == "---":
            end = i
            break
        if ":" in ln and not ln.startswith("  ") and not ln.startswith("- "):
            k, v = ln.split(":", 1)
            key = k.strip()
            keys.add(key)
            values[key] = v.strip()

    if end == -1:
        return set(), {}, -1, -1, lines
    return keys, values, 0, end, lines


def infer_record_type(path: Path, values: Dict[str, str]) -> str:
    if values.get("type") in TYPE_REQUIRED:
        return values["type"]
    name = path.stem.lower()
    for t in TYPE_REQUIRED.keys():
        if t in name:
            return t
    return "memory"


def default_fields_for(record_type: str) -> Dict[str, str]:
    ts = now_iso()
    date_key = datetime.now().strftime("%Y%m%d")
    base = {
        "id": f"{record_type}-{date_key}-auto",
        "type": record_type,
        "title": "AUTO-FIX: 请补充标题",
        "created_at": ts,
        "source_agent": "workspace-general-agent",
    }

    specific = {
        "goal": {
            "task_goal": "TODO: 补充任务目标",
            "constraints": "TODO: 补充约束条件",
            "success_criteria": "TODO: 补充成功标准",
        },
        "evidence": {
            "source": "TODO: 补充来源",
            "timestamp": ts,
            "credibility_level": "medium",
        },
        "failure": {
            "failure_reason": "TODO: 补充失败原因",
            "fix_action": "TODO: 补充修复动作",
            "recurrence_condition": "TODO: 补充复发条件",
        },
        "memory": {
            "lifecycle": "P1",
            "summary": "TODO: 补充记忆摘要",
            "promote_rule": "TODO: 补充晋升规则",
        },
    }[record_type]
    base.update(specific)
    return base


def build_frontmatter(fields: Dict[str, str]) -> str:
    ordered = []
    # 先 common
    for k in REQUIRED_COMMON:
        ordered.append((k, fields.get(k, "")))
    # 再 type-specific
    rtype = fields.get("type", "memory")
    for k in TYPE_REQUIRED.get(rtype, []):
        ordered.append((k, fields.get(k, "")))

    lines = ["---"]
    for k, v in ordered:
        lines.append(f"{k}: {v}")
    lines.append("---")
    lines.append("")
    return "\n".join(lines)


def apply_autofix(path: Path, text: str, report: ValidationReport) -> str:
    keys, values, start, end, lines = parse_frontmatter(text)
    record_type = infer_record_type(path, values)
    defaults = default_fields_for(record_type)

    changed = False

    if start == -1:
        fm = build_frontmatter(defaults)
        new_text = fm + text.lstrip("\n")
        path.write_text(new_text, encoding="utf-8")
        report.add_fix(path)
        return new_text

    missing = []
    for key in REQUIRED_COMMON + TYPE_REQUIRED.get(record_type, []):
        if key not in keys:
            missing.append(key)

    invalid_enum_fixes: Dict[str, str] = {}
    lc = values.get("lifecycle", "")
    if record_type == "memory" and lc and lc not in LIFECYCLES:
        invalid_enum_fixes["lifecycle"] = "P1"
    cl = values.get("credibility_level", "").lower()
    if record_type == "evidence" and cl and cl not in CREDIBILITY:
        invalid_enum_fixes["credibility_level"] = "medium"

    if missing or invalid_enum_fixes:
        # 更新已存在但枚举非法字段
        for i in range(1, end):
            line = lines[i]
            if ":" not in line:
                continue
            k, _ = line.split(":", 1)
            key = k.strip()
            if key in invalid_enum_fixes:
                lines[i] = f"{key}: {invalid_enum_fixes[key]}"
                changed = True

        # 在 frontmatter 结束前插入缺失字段
        insert_lines = []
        for key in missing:
            insert_lines.append(f"{key}: {defaults.get(key, 'TODO: 补充')}" )
        if insert_lines:
            lines = lines[:end] + insert_lines + lines[end:]
            changed = True

    if changed:
        new_text = "\n".join(lines).rstrip() + "\n"
        path.write_text(new_text, encoding="utf-8")
        report.add_fix(path)
        return new_text

    return text


def check_forbidden(path: Path, text: str, report: ValidationReport) -> None:
    for name, pattern in FORBIDDEN_PATTERNS:
        if pattern.search(text):
            report.add_issue(path, "forbidden_content", f"命中禁止项: {name}")


def validate_record(path: Path, report: ValidationReport, autofix: bool) -> None:
    text = path.read_text(encoding="utf-8", errors="ignore")

    # 先扫禁止项
    check_forbidden(path, text, report)

    keys, values, start, end, _ = parse_frontmatter(text)
    if start == -1 and autofix:
        text = apply_autofix(path, text, report)
        keys, values, start, end, _ = parse_frontmatter(text)

    if start == -1:
        report.add_issue(path, "missing_frontmatter", "记录文件必须包含 YAML frontmatter")
        return

    rec_type = infer_record_type(path, values)

    # type 必须合法
    if rec_type not in TYPE_REQUIRED:
        report.add_issue(path, "invalid_type", f"type 必须是 {list(TYPE_REQUIRED.keys())} 之一")
        return

    # 若 type 值缺失/非法，autofix 补上
    if values.get("type") != rec_type and autofix:
        text = apply_autofix(path, text, report)
        keys, values, _, _, _ = parse_frontmatter(text)

    missing = []
    for key in REQUIRED_COMMON + TYPE_REQUIRED[rec_type]:
        if key not in keys:
            missing.append(key)

    if missing and autofix:
        text = apply_autofix(path, text, report)
        keys, values, _, _, _ = parse_frontmatter(text)
        missing = [k for k in REQUIRED_COMMON + TYPE_REQUIRED[rec_type] if k not in keys]

    for key in missing:
        report.add_issue(path, "missing_field", f"缺少字段: {key}")

    if rec_type == "memory":
        lc = values.get("lifecycle", "")
        if lc and lc not in LIFECYCLES:
            if autofix:
                text = apply_autofix(path, text, report)
                _, values2, _, _, _ = parse_frontmatter(text)
                lc2 = values2.get("lifecycle", "")
                if lc2 not in LIFECYCLES:
                    report.add_issue(path, "invalid_lifecycle", f"lifecycle 必须是 {sorted(LIFECYCLES)}")
            else:
                report.add_issue(path, "invalid_lifecycle", f"lifecycle 必须是 {sorted(LIFECYCLES)}")

    if rec_type == "evidence":
        level = values.get("credibility_level", "").lower()
        if level and level not in CREDIBILITY:
            if autofix:
                text = apply_autofix(path, text, report)
                _, values2, _, _, _ = parse_frontmatter(text)
                level2 = values2.get("credibility_level", "").lower()
                if level2 not in CREDIBILITY:
                    report.add_issue(path, "invalid_credibility", f"credibility_level 必须是 {sorted(CREDIBILITY)}")
            else:
                report.add_issue(path, "invalid_credibility", f"credibility_level 必须是 {sorted(CREDIBILITY)}")


def validate_baseline_files(report: ValidationReport) -> None:
    for file_name in ["global-decisions.md", "tooling-facts.md", "handoff.md"]:
        p = SHARED_DIR / file_name
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        check_forbidden(p, text, report)


def validate_all(report: ValidationReport, autofix: bool) -> None:
    validate_baseline_files(report)

    for path in sorted(RECORDS_DIR.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        report.validated_files += 1
        validate_record(path, report, autofix=autofix)


def dedupe_issues(issues: List[ValidationIssue]) -> List[ValidationIssue]:
    seen = set()
    out = []
    for it in issues:
        key = (it.file, it.rule, it.detail)
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


def emit_tickets(issues: List[ValidationIssue], json_path: Path, md_path: Path) -> None:
    grouped: Dict[str, List[ValidationIssue]] = {}
    for it in issues:
        grouped.setdefault(it.file, []).append(it)

    tickets = []
    for file, items in grouped.items():
        actions = []
        for it in items:
            if it.rule in {"missing_frontmatter", "missing_field", "invalid_lifecycle", "invalid_credibility", "invalid_type"}:
                actions.append("运行 shared_soul_guard.py --autofix-missing-fields 修复结构字段")
            elif it.rule == "forbidden_content":
                actions.append("人工去敏与删噪：移除原始聊天、未验证猜测、凭据样式文本")
            else:
                actions.append("人工复核")
        ticket = {
            "file": file,
            "issue_count": len(items),
            "issues": [it.__dict__ for it in items],
            "suggested_actions": sorted(set(actions)),
            "created_at": now_iso(),
            "status": "open",
        }
        tickets.append(ticket)

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps({"tickets": tickets}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Shared Soul 修复工单",
        "",
        f"生成时间：{now_iso()}",
        f"工单数：{len(tickets)}",
        "",
    ]
    for i, t in enumerate(tickets, 1):
        lines.append(f"## {i}. {t['file']}")
        lines.append(f"- issue_count: {t['issue_count']}")
        lines.append("- issues:")
        for it in t["issues"]:
            lines.append(f"  - [{it['rule']}] {it['detail']}")
        lines.append("- suggested_actions:")
        for a in t["suggested_actions"]:
            lines.append(f"  - {a}")
        lines.append("")

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Shared Soul Guard")
    parser.add_argument("--init-only", action="store_true", help="只初始化模板，不做校验")
    parser.add_argument("--force", action="store_true", help="覆盖初始化模板")
    parser.add_argument("--strict", action="store_true", help="发现问题时返回非0")
    parser.add_argument("--autofix-missing-fields", action="store_true", help="自动补齐 records 结构字段")
    parser.add_argument("--emit-tickets", action="store_true", help="发现问题时写出修复工单")
    parser.add_argument("--report", type=str, default="", help="输出 JSON 报告路径")
    parser.add_argument("--tickets-json", type=str, default="tasks/shared-soul-fix-tickets.json", help="工单 JSON 路径（相对 workspace）")
    parser.add_argument("--tickets-md", type=str, default="tasks/shared-soul-fix-tickets.md", help="工单 Markdown 路径（相对 workspace）")
    args = parser.parse_args()

    report = ValidationReport()
    ensure_templates(force=args.force, report=report)

    if not args.init_only:
        validate_all(report, autofix=args.autofix_missing_fields)

    report.issues = dedupe_issues(report.issues)
    report.ok = len(report.issues) == 0

    if args.emit_tickets and report.issues:
        jpath = WORKSPACE / args.tickets_json
        mpath = WORKSPACE / args.tickets_md
        emit_tickets(report.issues, jpath, mpath)

    data = report.to_dict()
    print(json.dumps(data, ensure_ascii=False, indent=2))

    if args.report:
        rp = Path(args.report)
        if not rp.is_absolute():
            rp = WORKSPACE / rp
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.strict and not report.ok:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
Shared Soul Guard
- 初始化“共享灵魂”结构化模板
- 校验 shared-memory 是否只保留可复用结构化经验
- 检查禁止项：噪声对话、未验证猜测、高风险凭据
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

BASE = Path("/root/.openclaw")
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
    validated_files: int = 0
    issues: List[ValidationIssue] = field(default_factory=list)

    def add_issue(self, file: Path, rule: str, detail: str) -> None:
        self.ok = False
        self.issues.append(ValidationIssue(str(file), rule, detail))

    def to_dict(self) -> Dict:
        return {
            "ok": self.ok,
            "initialized_files": self.initialized_files,
            "validated_files": self.validated_files,
            "issues": [issue.__dict__ for issue in self.issues],
        }


def ensure_templates(force: bool, report: ValidationReport) -> None:
    SHARED_DIR.mkdir(parents=True, exist_ok=True)
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    RECORDS_DIR.mkdir(parents=True, exist_ok=True)

    for path, content in TEMPLATE_FILES.items():
        if force or not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content.strip() + "\n", encoding="utf-8")
            report.initialized_files.append(str(path))


def parse_frontmatter(text: str) -> Dict[str, str]:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return {}
    data: Dict[str, str] = {}
    i = 1
    while i < len(lines):
        line = lines[i].strip()
        if line == "---":
            break
        if ":" in line:
            k, v = line.split(":", 1)
            data[k.strip()] = v.strip()
        i += 1
    return data


def validate_record(path: Path, report: ValidationReport) -> None:
    text = path.read_text(encoding="utf-8", errors="ignore")
    meta = parse_frontmatter(text)

    if not meta:
        report.add_issue(path, "missing_frontmatter", "记录文件必须包含 YAML frontmatter")
        return

    for key in REQUIRED_COMMON:
        if not meta.get(key):
            report.add_issue(path, "missing_field", f"缺少通用字段: {key}")

    rec_type = meta.get("type", "")
    if rec_type not in TYPE_REQUIRED:
        report.add_issue(path, "invalid_type", f"type 必须是 {list(TYPE_REQUIRED.keys())} 之一")
        return

    for key in TYPE_REQUIRED[rec_type]:
        if not meta.get(key):
            report.add_issue(path, "missing_field", f"缺少类型字段: {key}")

    if rec_type == "memory":
        lc = meta.get("lifecycle", "")
        if lc not in LIFECYCLES:
            report.add_issue(path, "invalid_lifecycle", f"lifecycle 必须是 {sorted(LIFECYCLES)}")

    if rec_type == "evidence":
        level = meta.get("credibility_level", "").lower()
        if level not in CREDIBILITY:
            report.add_issue(path, "invalid_credibility", f"credibility_level 必须是 {sorted(CREDIBILITY)}")

    for name, pattern in FORBIDDEN_PATTERNS:
        if pattern.search(text):
            report.add_issue(path, "forbidden_content", f"命中禁止项: {name}")


def validate_baseline_files(report: ValidationReport) -> None:
    for file_name in ["global-decisions.md", "tooling-facts.md", "handoff.md"]:
        p = SHARED_DIR / file_name
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for name, pattern in FORBIDDEN_PATTERNS:
            if pattern.search(text):
                report.add_issue(p, "forbidden_content", f"命中禁止项: {name}")


def validate_all(report: ValidationReport) -> None:
    validate_baseline_files(report)

    for path in sorted(RECORDS_DIR.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        report.validated_files += 1
        validate_record(path, report)


def main() -> int:
    parser = argparse.ArgumentParser(description="Shared Soul Guard")
    parser.add_argument("--init-only", action="store_true", help="只初始化模板，不做校验")
    parser.add_argument("--force", action="store_true", help="覆盖初始化模板")
    parser.add_argument("--strict", action="store_true", help="发现问题时返回非0")
    parser.add_argument("--report", type=str, default="", help="输出 JSON 报告路径")
    args = parser.parse_args()

    report = ValidationReport()
    ensure_templates(force=args.force, report=report)

    if not args.init_only:
        validate_all(report)

    data = report.to_dict()
    print(json.dumps(data, ensure_ascii=False, indent=2))

    if args.report:
        rp = Path(args.report)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.strict and not report.ok:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
多 Agent 分层记忆维护脚本
- 为各 agent memory 目录生成 .abstract 索引
- 给记忆文件补 lifecycle(P0/P1/P2) 标签
- 自动归档过期记忆
- 初始化 shared-memory 共享层
- 补充 AGENTS.md 的跨 Agent 记忆同步规则（幂等）
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

BASE = Path("/root/.openclaw")
WORKSPACES = [
    BASE / "workspace-general-agent",
    BASE / "workspace-cognitive-agent",
    BASE / "workspace-stock-analyst-agent",
    BASE / "workspace-tech-explorer-agent",
    BASE / "workspace-trend-agent",
    BASE / "workspace-writer-agent",
]
SHARED_DIR = BASE / "shared-memory"

DATE_RE = re.compile(r"(20\d{2}-\d{2}-\d{2})")

SYNC_SECTION = """
## 🤝 Cross-Agent Memory Sync（分层记忆）

### 分层约定
- **本地层（Local）**：`memory/`，保存该 Agent 的原始会话记忆。
- **长期层（Durable）**：`MEMORY.md`，保存该 Agent 的稳定偏好与长期结论。
- **共享层（Shared）**：`/root/.openclaw/shared-memory/`，保存跨 Agent 需要复用的共识信息。

### 生命周期标签（必须）
- `P0`：0-2 天内高活跃记忆（热数据，优先读写）。
- `P1`：3-14 天沉淀记忆（温数据，按需读取）。
- `P2`：15 天以上低活跃记忆（冷数据，候选归档）。

### 同步规则
1. 会影响多个 Agent 执行结果的规则/决策，先写本地，再写入 `shared-memory/`。
2. 每次启动时，先读本地 `memory/.abstract`，再按任务需要读取 `shared-memory/.abstract`。
3. 严禁把私密对话原文直接写入共享层；共享层只保留去敏后的结论与规则。
4. 每日清理脚本负责：标签刷新、索引重建、过期归档；归档后必须可追溯。
""".strip("\n")


def infer_date(path: Path) -> dt.date:
    m = DATE_RE.search(path.name)
    if m:
        try:
            return dt.date.fromisoformat(m.group(1))
        except ValueError:
            pass
    ts = path.stat().st_mtime
    return dt.datetime.fromtimestamp(ts).date()


def classify_lifecycle(file_date: dt.date, today: dt.date) -> str:
    age = (today - file_date).days
    if age <= 2:
        return "P0"
    if age <= 14:
        return "P1"
    return "P2"


def upsert_header(content: str, lifecycle: str) -> Tuple[str, bool]:
    """在 markdown 顶部写入/更新 tags 与 lifecycle。"""
    original = content
    lines = content.splitlines(keepends=False)

    # 定位头部 metadata 区（前 10 行以内）
    scan_limit = min(10, len(lines))
    tags_idx = None
    lifecycle_idx = None
    for i in range(scan_limit):
        s = lines[i].strip()
        if s.startswith("tags:"):
            tags_idx = i
        if s.startswith("lifecycle:"):
            lifecycle_idx = i
        if s.startswith("#") and i > 0:
            break

    lifecycle_tag = f"lifecycle:{lifecycle}"

    def normalize_tags(raw: str) -> str:
        raw = raw.strip()
        if not raw.startswith("tags:"):
            return f"tags: [memory, {lifecycle_tag}]"
        body = raw[len("tags:"):].strip()
        if body.startswith("[") and body.endswith("]"):
            items = [x.strip() for x in body[1:-1].split(",") if x.strip()]
            items = [x for x in items if not x.lower().startswith("lifecycle:")]
            if lifecycle_tag not in items:
                items.append(lifecycle_tag)
            return "tags: [" + ", ".join(items) + "]"
        return f"tags: [memory, {lifecycle_tag}]"

    if tags_idx is None:
        # 插入默认 tags + lifecycle
        insertion = [f"tags: [memory, {lifecycle_tag}]", f"lifecycle: {lifecycle}", ""]
        lines = insertion + lines
    else:
        lines[tags_idx] = normalize_tags(lines[tags_idx])
        if lifecycle_idx is None:
            lines.insert(tags_idx + 1, f"lifecycle: {lifecycle}")
        else:
            lines[lifecycle_idx] = f"lifecycle: {lifecycle}"

    # 去重：如果多次插入 lifecycle，保留第一个
    seen = False
    cleaned = []
    for ln in lines:
        if ln.strip().startswith("lifecycle:"):
            if seen:
                continue
            seen = True
            cleaned.append(f"lifecycle: {lifecycle}")
        else:
            cleaned.append(ln)

    updated = "\n".join(cleaned).rstrip() + "\n"
    return updated, updated != original


def first_summary_line(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="ignore")
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.startswith("tags:") or s.startswith("lifecycle:"):
            continue
        if s.startswith("#"):
            s = s.lstrip("#").strip()
        return s[:120]
    return "(empty)"


def write_memory_abstract(memory_dir: Path, entries: List[Tuple[str, str, str, str]]) -> None:
    p0 = sum(1 for _, lc, *_ in entries if lc == "P0")
    p1 = sum(1 for _, lc, *_ in entries if lc == "P1")
    p2 = sum(1 for _, lc, *_ in entries if lc == "P2")
    now = dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")

    lines = [
        "# Memory Abstract Index",
        f"updated_at: {now}",
        f"total: {len(entries)} | P0: {p0} | P1: {p1} | P2: {p2}",
        "",
        "## Entries",
    ]
    for name, lc, date_s, summary in entries:
        lines.append(f"- `{name}` | {lc} | {date_s} | {summary}")

    (memory_dir / ".abstract").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def ensure_shared_memory() -> None:
    SHARED_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "README.md": """# shared-memory

跨 Agent 共享记忆层（去敏后的共识层）。

## 设计目标
- 放跨 Agent 都需要复用的稳定规则与决策。
- 不放私密原文，不放高噪声过程日志。

## 推荐文件
- `global-decisions.md`：系统级决策与策略基线。
- `tooling-facts.md`：工具能力、限制、兼容性结论。
- `handoff.md`：跨 Agent 交接要点。

## 生命周期
- 共享层默认偏向 P1/P2（稳定信息），P0 信息应先在本地沉淀再晋升。
""",
        "global-decisions.md": "# Global Decisions\n\n- 待补充\n",
        "tooling-facts.md": "# Tooling Facts\n\n- 待补充\n",
        "handoff.md": "# Cross-Agent Handoff\n\n- 待补充\n",
    }
    for fn, content in files.items():
        p = SHARED_DIR / fn
        if not p.exists():
            p.write_text(content.strip() + "\n", encoding="utf-8")


def write_shared_abstract() -> None:
    now = dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    md_files = sorted([p for p in SHARED_DIR.glob("*.md") if p.name != ".abstract"])
    lines = [
        "# Shared Memory Abstract",
        f"updated_at: {now}",
        f"total: {len(md_files)}",
        "",
        "## Files",
    ]
    for p in md_files:
        summary = first_summary_line(p)
        lines.append(f"- `{p.name}` | {summary}")
    (SHARED_DIR / ".abstract").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def patch_agents_md(workspace: Path) -> bool:
    p = workspace / "AGENTS.md"
    if not p.exists():
        return False
    text = p.read_text(encoding="utf-8")
    if "## 🤝 Cross-Agent Memory Sync（分层记忆）" in text:
        return False

    insert_at = text.find("## Safety")
    if insert_at == -1:
        new_text = text.rstrip() + "\n\n" + SYNC_SECTION + "\n"
    else:
        new_text = text[:insert_at].rstrip() + "\n\n" + SYNC_SECTION + "\n\n" + text[insert_at:]

    p.write_text(new_text, encoding="utf-8")
    return True


def write_shared_pointer(memory_dir: Path) -> None:
    """在每个 workspace 的 memory 下写入共享层指针，保证现有检索链路可发现 shared-memory。"""
    pointer = memory_dir / "shared-memory-pointer.md"
    content = f"""tags: [memory, shared, lifecycle:P1]
lifecycle: P1

# Shared Memory Pointer

- Shared path: `{SHARED_DIR}`
- Index file: `{SHARED_DIR / '.abstract'}`
- Rule: 跨 Agent 的稳定结论写入 shared-memory；原始私密上下文保留在各自本地 memory。
- Compatibility: 现有 `memory_search` 默认只检索当前 workspace 的 `memory/*.md`，因此保留本指针文件用于可发现性。
"""
    pointer.write_text(content, encoding="utf-8")


def process_workspace(workspace: Path, archive_days: int, do_archive: bool) -> Dict[str, int]:
    memory_dir = workspace / "memory"
    memory_dir.mkdir(exist_ok=True)
    today = dt.date.today()

    changed = 0
    archived = 0
    scanned = 0
    entries: List[Tuple[str, str, str, str]] = []

    for md in sorted(memory_dir.glob("*.md")):
        # 归档目录下文件不重复处理
        if "/archive/" in str(md):
            continue
        scanned += 1

        file_date = infer_date(md)
        lifecycle = classify_lifecycle(file_date, today)

        content = md.read_text(encoding="utf-8", errors="ignore")
        updated, is_changed = upsert_header(content, lifecycle)
        if is_changed:
            md.write_text(updated, encoding="utf-8")
            changed += 1

        age = (today - file_date).days
        if do_archive and age > archive_days:
            target_dir = memory_dir / "archive" / file_date.strftime("%Y-%m")
            target_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(md), str(target_dir / md.name))
            archived += 1
            continue

        summary = first_summary_line(md)
        entries.append((md.name, lifecycle, file_date.isoformat(), summary))

    entries.sort(key=lambda x: x[0], reverse=False)
    write_memory_abstract(memory_dir, entries)
    write_shared_pointer(memory_dir)

    return {
        "scanned": scanned,
        "changed": changed,
        "archived": archived,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Layered memory maintenance for multi-agent")
    parser.add_argument("--archive-days", type=int, default=30, help="Days to archive old memory files")
    parser.add_argument("--no-archive", action="store_true", help="Do not move old files to archive")
    parser.add_argument("--skip-agents-patch", action="store_true", help="Do not patch AGENTS.md")
    args = parser.parse_args()

    ensure_shared_memory()

    summary = {}
    for ws in WORKSPACES:
        summary[ws.name] = process_workspace(
            workspace=ws,
            archive_days=args.archive_days,
            do_archive=not args.no_archive,
        )

    write_shared_abstract()

    patched = 0
    if not args.skip_agents_patch:
        for ws in WORKSPACES:
            if patch_agents_md(ws):
                patched += 1

    print("Layered memory maintenance completed")
    for k, v in summary.items():
        print(f"- {k}: scanned={v['scanned']}, changed={v['changed']}, archived={v['archived']}")
    print(f"- patched_agents_md={patched}")
    print(f"- shared_memory={SHARED_DIR}")


if __name__ == "__main__":
    main()

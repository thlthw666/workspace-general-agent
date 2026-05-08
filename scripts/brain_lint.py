#!/usr/bin/env python3
"""
brain_lint.py — L1记忆层Lint工具
职责：对当日 memory/ 碎片做质量检查（结构/标签/lifecycle标注）
HEARTBEAT.md 0.5步配套工具

调用方式（与 memory_lifecycle_maintenance.py 共用底层）:
  python3 scripts/brain_lint.py [--workspace PATH] [--date YYYY-MM-DD]
"""
import argparse
import sys
from pathlib import Path

# 复用 memory_lifecycle_maintenance 的底层函数
sys.path.insert(0, str(Path(__file__).parent))
from memory_lifecycle_maintenance import process_workspace
import datetime as dt

TZ = dt.timezone(dt.timedelta(hours=8))

def main():
    p = argparse.ArgumentParser(description="brain_lint — L1记忆层Lint")
    p.add_argument("--workspace", default="/root/.openclaw/workspace-general-agent")
    p.add_argument("--date", default=None, help="YYYY-MM-DD，默认今天")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    workspace = Path(args.workspace)
    date_str = args.date or dt.datetime.now(TZ).strftime("%Y-%m-%d")
    memory_dir = workspace / "memory"

    print(f"[brain_lint] workspace={workspace.name} date={date_str} dry={args.dry_run}")

    # 只做lint检查，不做归档
    fragment_files = sorted(memory_dir.glob(f"{date_str}-*.md"))
    canonical = memory_dir / f"{date_str}.md"

    issues = []
    for frag in fragment_files:
        content = frag.read_text(encoding="utf-8")
        # 基本结构检查
        if "# Session:" not in content and "## " not in content:
            issues.append(f"  ⚠️  {frag.name}: 缺少标题级结构")
        if "lifecycle:" not in content.lower():
            issues.append(f"  ⚠️  {frag.name}: 缺少lifecycle标签")
        # 检查是否只有空行
        if len(content.strip()) < 20:
            issues.append(f"  ⚠️  {frag.name}: 内容过短（<20字节）")

    if canonical.exists():
        c = canonical.read_text(encoding="utf-8")
        if len(c.strip()) < 50:
            issues.append(f"  ⚠️  {canonical.name}: canonical内容过短")

    if issues:
        print(f"[brain_lint] 发现 {len(issues)} 个问题:")
        for i in issues:
            print(i)
    else:
        print("[brain_lint] ✅ Lint通过，无结构问题")

    print(f"[brain_lint] 碎片数: {len(fragment_files)}, canonical: {'存在' if canonical.exists() else '不存在'}")
    return 0 if not issues else 1

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
memory_compactor.py — 记忆压缩合并工具
职责：将当日 YYYY-MM-DD-HHMM.md 碎片追加合并到 canonical YYYY-MM-DD.md
HEARTBEAT.md 0.5步指定工具

调用方式:
  python3 scripts/memory_compactor.py [--workspace PATH] [--date YYYY-MM-DD] [--dry-run]
"""
import argparse
import sys
from pathlib import Path
import datetime as dt
import re

TZ = dt.timezone(dt.timedelta(hours=8))
FRAGMENT_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})-(\d{4})\.md$')

def main():
    p = argparse.ArgumentParser(description="memory_compactor — 记忆压缩合并")
    p.add_argument("--workspace", default="/root/.openclaw/workspace-general-agent")
    p.add_argument("--date", default=None, help="YYYY-MM-DD，默认今天")
    p.add_argument("--dry-run", action="store_true", help="预览，不实际写入")
    p.add_argument("--no-delete", action="store_false", dest="delete", default=True, help="合并后不删除碎片")
    args = p.parse_args()

    workspace = Path(args.workspace)
    date_str = args.date or dt.datetime.now(TZ).strftime("%Y-%m-%d")
    memory_dir = workspace / "memory"

    print(f"[memory_compactor] workspace={workspace.name} date={date_str} dry={args.dry_run}")

    fragment_files = []
    for f in sorted(memory_dir.glob(f"{date_str}-*.md")):
        if f.name == f"{date_str}.md":
            continue
        if FRAGMENT_RE.match(f.name):
            fragment_files.append(f)

    if not fragment_files:
        print("[memory_compactor] ✅ 无碎片需要合并")
        return 0

    print(f"[memory_compactor] 发现 {len(fragment_files)} 个碎片:")

    canonical = memory_dir / f"{date_str}.md"
    canonical_content = canonical.read_text(encoding="utf-8") if canonical.exists() else f"# {date_str}\n\n"

    for frag in fragment_files:
        frag_content = frag.read_text(encoding="utf-8")
        new_content = canonical_content.rstrip() + "\n\n" + frag_content
        print(f"  合并: {frag.name} ({len(frag_content)}字节)")
        if not args.dry_run:
            canonical.write_text(new_content, encoding="utf-8")
            canonical_content = new_content
            if args.delete:
                frag.unlink()
                print(f"  删除: {frag.name}")

    if args.dry_run:
        print("[memory_compactor] ⚠️ DRY-RUN: 未实际写入")

    print(f"[memory_compactor] ✅ 完成，碎片数={len(fragment_files)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())

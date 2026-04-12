#!/usr/bin/env python3
"""Generate a user-visible progress update in a fixed 4-field format.

Usage:
  python3 scripts/progress_checkpoint.py \
    --task "技能盘点飞书文档" \
    --done "已完成扫描与摘要文档创建" \
    --blocker "飞书大表一次性写入 400" \
    --switched "已切换为分段小表 + 附件方案" \
    --next "补全剩余表格并回传链接"
"""

from __future__ import annotations
import argparse
import json


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--task", required=True)
    p.add_argument("--done", default="无")
    p.add_argument("--blocker", default="无")
    p.add_argument("--switched", default="无")
    p.add_argument("--next", dest="next_step", default="无")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    payload = {
        "task": args.task,
        "done": args.done.strip() or "无",
        "blocker": args.blocker.strip() or "无",
        "switched": args.switched.strip() or "无",
        "next": args.next_step.strip() or "无",
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(
        f"进度更新｜{payload['task']}\n"
        f"- 已完成：{payload['done']}\n"
        f"- 当前卡点：{payload['blocker']}\n"
        f"- 已切换方案：{payload['switched']}\n"
        f"- 下一次更新点：{payload['next']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

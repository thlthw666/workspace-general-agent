#!/usr/bin/env python3
"""Feishu interactive-card reply context hotfix.

用途：
- 关闭 Feishu 入站在“回复 interactive card”场景下的 `ReplyToBody` 注入，
  避免 reply context 被再次包装进通用 inbound metadata，造成 user 正文污染/重复放大。

策略：
- 仅当 quoted/replied message 的 `contentType === "interactive"` 时，
  将 `ReplyToBody` 置为 `void 0`。
- 不影响：
  - `ReplyToId` 保留
  - `buildFeishuAgentBody()` 里的最小 inline 预览（例如 `[Replying to: "[Interactive Card]"]`）
  - 非 interactive 的普通 quote/reply 上下文

目标文件：
- /usr/lib/node_modules/openclaw/dist/monitor-CSBp_cwj.js
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path

TARGET = Path("/usr/lib/node_modules/openclaw/dist/monitor-CSBp_cwj.js")
BACKUP_DIR = Path("/root/.openclaw/workspace-general-agent/archive/feishu-interactive-reply-context-hotfix")

OLD = '\t\t\t\tReplyToBody: quotedContent ?? void 0,\n'
NEW = '\t\t\t\tReplyToBody: quotedMessageInfo?.contentType === "interactive" ? void 0 : quotedContent ?? void 0,\n'


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()


def read_target() -> str:
    return TARGET.read_text(encoding="utf-8", errors="ignore")


def state(text: str | None = None) -> str:
    text = text if text is not None else read_target()
    has_old = OLD in text
    has_new = NEW in text
    if has_new and not has_old:
        return "patched"
    if has_old and not has_new:
        return "original"
    if has_old and has_new:
        return "ambiguous"
    return "unknown"


def latest_backup() -> Path | None:
    if not BACKUP_DIR.exists():
        return None
    backups = sorted(BACKUP_DIR.glob("monitor-CSBp_cwj.js.*.bak"))
    return backups[-1] if backups else None


def backup() -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dst = BACKUP_DIR / f"monitor-CSBp_cwj.js.{datetime.now().strftime('%Y%m%d-%H%M%S')}.bak"
    shutil.copy2(TARGET, dst)
    return dst


def do_apply() -> int:
    text = read_target()
    st = state(text)
    if st == "patched":
        print("already_patched=true")
        return 0
    if st != "original":
        print(f"apply_failed=unexpected_state:{st}")
        return 2
    bak = backup()
    text = text.replace(OLD, NEW, 1)
    TARGET.write_text(text, encoding="utf-8")
    print("patched=true")
    print(f"backup={bak}")
    print(f"sha256={sha256_text(text)}")
    return 0


def do_status() -> int:
    text = read_target()
    print(f"state={state(text)}")
    print(f"target={TARGET}")
    print(f"sha256={sha256_text(text)}")
    print(f"latest_backup={latest_backup() or 'none'}")
    return 0


def do_verify() -> int:
    text = read_target()
    st = state(text)
    print(f"state={st}")
    print(f"has_old={'yes' if OLD in text else 'no'}")
    print(f"has_new={'yes' if NEW in text else 'no'}")
    return 0 if st == "patched" else 1


def do_revert() -> int:
    text = read_target()
    st = state(text)
    if st == "original":
        print("already_original=true")
        return 0
    bak = latest_backup()
    if bak and bak.exists():
        shutil.copy2(bak, TARGET)
        print(f"reverted_from={bak}")
        return 0
    if st == "patched":
        text = text.replace(NEW, OLD, 1)
        TARGET.write_text(text, encoding="utf-8")
        print("reverted=true")
        print("revert_source=synthetic")
        return 0
    print(f"revert_failed=unexpected_state:{st}")
    return 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["status", "apply", "verify", "revert"])
    args = ap.parse_args()
    return {
        "status": do_status,
        "apply": do_apply,
        "verify": do_verify,
        "revert": do_revert,
    }[args.action]()


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Hotfix: stop duplicating Feishu DM reply preview in buildFeishuAgentBody.

Problem:
- In Feishu direct chats, the inbound `ctx.content` may already contain reply preview text.
- `buildFeishuAgentBody()` currently prepends `[Replying to: "..."]\n\n${ctx.content}` whenever quotedContent exists.
- This can double-inject the replied body, causing the user-visible inbound text to include
  the previous assistant reply again (sometimes twice when platform payload is already duplicated).

Strategy:
- Patch buildFeishuAgentBody(params) so quotedContent prefix is only added for group chats.
- Direct chats keep ctx.content as-is.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
from datetime import datetime
from pathlib import Path

TARGET = Path('/usr/lib/node_modules/openclaw/dist/monitor-CSBp_cwj.js')
BACKUP_DIR = Path('/root/.openclaw/workspace-general-agent/archive/feishu-dm-quoted-prefix-hotfix')

OLD = '\tif (quotedContent) messageBody = `[Replying to: "${quotedContent}"]\\n\\n${ctx.content}`;\n'
NEW = '\tif (quotedContent && ctx.chatType === "group") messageBody = `[Replying to: "${quotedContent}"]\\n\\n${ctx.content}`;\n'


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8', errors='ignore')).hexdigest()


def read_target() -> str:
    return TARGET.read_text(encoding='utf-8', errors='ignore')


def state(text: str | None = None) -> str:
    text = text if text is not None else read_target()
    has_old = OLD in text
    has_new = NEW in text
    if has_new and not has_old:
        return 'patched'
    if has_old and not has_new:
        return 'original'
    return 'partial_or_unknown'


def backup() -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dst = BACKUP_DIR / f"monitor-CSBp_cwj.js.{datetime.now().strftime('%Y%m%d-%H%M%S')}.bak"
    shutil.copy2(TARGET, dst)
    return dst


def do_apply() -> int:
    text = read_target()
    st = state(text)
    if st == 'patched':
        print('already_patched=true')
        print(f'sha256={sha256_text(text)}')
        return 0
    if OLD not in text:
        print(f'apply_failed=unexpected_state:{st}')
        return 2
    bak = backup()
    text = text.replace(OLD, NEW, 1)
    TARGET.write_text(text, encoding='utf-8')
    print('patched=true')
    print(f'backup={bak}')
    print(f'sha256={sha256_text(text)}')
    return 0


def do_verify() -> int:
    text = read_target()
    st = state(text)
    print(f'state={st}')
    print(f'has_old={"yes" if OLD in text else "no"}')
    print(f'has_new={"yes" if NEW in text else "no"}')
    return 0 if st == 'patched' else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('action', choices=['apply', 'verify'])
    args = ap.parse_args()
    return do_apply() if args.action == 'apply' else do_verify()


if __name__ == '__main__':
    raise SystemExit(main())

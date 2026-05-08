#!/usr/bin/env python3
"""Hotfix: disable reply-tag threading for Feishu direct messages.

What it does:
1. Patch OpenClaw runtime so `replyToMode=off` really strips explicit reply tags
   for non-webchat channels.
2. Patch OpenClaw runtime so Feishu direct chats resolve reply threading mode to `off`
   by default, without relying on unsupported config fields.
3. Clean invalid Feishu reply-threading fields from openclaw.json so gateway can start.

Targets:
- /usr/lib/node_modules/openclaw/dist/reply-threading-QS0dTXc4.js
- /root/.openclaw/openclaw.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

RUNTIME = Path('/usr/lib/node_modules/openclaw/dist/reply-threading-QS0dTXc4.js')
CONFIG = Path('/root/.openclaw/openclaw.json')
BACKUP_DIR = Path('/root/.openclaw/workspace-general-agent/archive/feishu-dm-reply-tag-hotfix')

OLD_1 = 'return createReplyToModeFilter(mode, { allowExplicitReplyTagsWhenOff: normalized ? true : normalized === "webchat" });\n'
NEW_1 = 'return createReplyToModeFilter(mode, { allowExplicitReplyTagsWhenOff: normalized === "webchat" });\n'

OLD_2 = '''\tif (normalizedChatType === "direct") {\n\t\tconst legacyDirectMode = channelConfig?.dm?.replyToMode;\n\t\tif (legacyDirectMode !== void 0) return legacyDirectMode;\n\t}\n\treturn channelConfig?.replyToMode ?? "all";\n'''
NEW_2 = '''\tif (provider === "feishu" && normalizedChatType === "direct") return "off";\n\tif (normalizedChatType === "direct") {\n\t\tconst legacyDirectMode = channelConfig?.dm?.replyToMode;\n\t\tif (legacyDirectMode !== void 0) return legacyDirectMode;\n\t}\n\treturn channelConfig?.replyToMode ?? "all";\n'''


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8', errors='ignore')).hexdigest()


def ensure_backup_dir() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def backup_file(path: Path) -> Path:
    ensure_backup_dir()
    dst = BACKUP_DIR / f"{path.name}.{datetime.now().strftime('%Y%m%d-%H%M%S')}.bak"
    shutil.copy2(path, dst)
    return dst


def runtime_state(text: str | None = None) -> str:
    text = text if text is not None else RUNTIME.read_text(encoding='utf-8', errors='ignore')
    ok_1 = NEW_1 in text and OLD_1 not in text
    ok_2 = NEW_2 in text and OLD_2 not in text
    old_1 = OLD_1 in text
    old_2 = OLD_2 in text
    if ok_1 and ok_2:
        return 'patched'
    if (old_1 or ok_1) and (old_2 or ok_2):
        return 'partial'
    if old_1 and old_2:
        return 'original'
    return 'unknown'


def patch_runtime() -> None:
    text = RUNTIME.read_text(encoding='utf-8', errors='ignore')
    st = runtime_state(text)
    changed = False
    if OLD_1 in text:
        text = text.replace(OLD_1, NEW_1, 1)
        changed = True
    if OLD_2 in text:
        text = text.replace(OLD_2, NEW_2, 1)
        changed = True
    if not changed:
        print(f'runtime_state={st}')
        print(f'runtime_sha256={sha256_text(text)}')
        return
    bak = backup_file(RUNTIME)
    RUNTIME.write_text(text, encoding='utf-8')
    print('runtime_patched=true')
    print(f'runtime_backup={bak}')
    print(f'runtime_sha256={sha256_text(text)}')


def cleanup_config() -> None:
    data = json.loads(CONFIG.read_text(encoding='utf-8'))
    channels = data.get('channels') or {}
    feishu = channels.get('feishu') or {}
    changed = False
    if 'replyToModeByChatType' in feishu:
        feishu.pop('replyToModeByChatType', None)
        changed = True
    dm = feishu.get('dm')
    if isinstance(dm, dict) and 'replyToMode' in dm:
        dm.pop('replyToMode', None)
        changed = True
        if not dm:
            feishu.pop('dm', None)
    if changed:
        bak = backup_file(CONFIG)
        CONFIG.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('config_cleaned=true')
        print(f'config_backup={bak}')
    else:
        print('config_cleaned=false')


def status() -> None:
    runtime_text = RUNTIME.read_text(encoding='utf-8', errors='ignore')
    print(f'runtime_state={runtime_state(runtime_text)}')
    print(f'runtime_sha256={sha256_text(runtime_text)}')
    data = json.loads(CONFIG.read_text(encoding='utf-8'))
    feishu = ((data.get('channels') or {}).get('feishu') or {})
    print('feishu_config=' + json.dumps({
        'replyToMode': feishu.get('replyToMode'),
        'replyToModeByChatType': feishu.get('replyToModeByChatType'),
        'dm': feishu.get('dm'),
    }, ensure_ascii=False))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('action', choices=['status', 'apply'])
    args = ap.parse_args()
    if args.action == 'status':
        status()
        return 0
    patch_runtime()
    cleanup_config()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

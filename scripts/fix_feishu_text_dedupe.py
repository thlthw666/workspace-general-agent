#!/usr/bin/env python3
"""Hotfix: de-duplicate Feishu inbound text when parsed.text is duplicated.

Problem:
- Some Feishu DM / interactive reply flows arrive with parsed.text already duplicated,
  e.g. "A...A..." as the raw webhook text payload.
- OpenClaw currently returns parsed.text directly for messageType="text", which amplifies
  the platform-level duplication into the user-visible conversation.

Strategy:
- Patch parseMessageContent(content, "text") in monitor-CSBp_cwj.js
- Replace `return parsed.text || "";` with `return dedupeFeishuParsedText(parsed.text || "");`
- Inject helper `dedupeFeishuParsedText()` right before parseMessageContent().
- Heuristic is conservative: only collapse exact doubled halves (with trimmed equality),
  so normal repeated phrases are not altered.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
from datetime import datetime
from pathlib import Path

TARGET = Path('/usr/lib/node_modules/openclaw/dist/monitor-CSBp_cwj.js')
BACKUP_DIR = Path('/root/.openclaw/workspace-general-agent/archive/feishu-text-dedupe-hotfix')

OLD_RETURN = '\t\tif (messageType === "text") return parsed.text || "";\n'
NEW_RETURN = '\t\tif (messageType === "text") return dedupeFeishuParsedText(parsed.text || "");\n'
INJECT_ANCHOR = 'function parseMessageContent(content, messageType) {\n'
INJECT_HELPER = '''function dedupeFeishuParsedText(text) {\n\tif (typeof text !== "string") return "";\n\tconst raw = text;\n\tconst trimmed = raw.trim();\n\tif (!trimmed) return raw;\n\tif (trimmed.length % 2 !== 0) return raw;\n\tconst half = trimmed.length / 2;\n\tconst left = trimmed.slice(0, half).trim();\n\tconst right = trimmed.slice(half).trim();\n\tif (!left || left !== right) return raw;\n\treturn left;\n}\n'''


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8', errors='ignore')).hexdigest()


def read_target() -> str:
    return TARGET.read_text(encoding='utf-8', errors='ignore')


def state(text: str | None = None) -> str:
    text = text if text is not None else read_target()
    has_old = OLD_RETURN in text
    has_new = NEW_RETURN in text
    has_helper = INJECT_HELPER in text
    if has_new and has_helper and not has_old:
        return 'patched'
    if has_old and not has_new and not has_helper:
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
    if OLD_RETURN not in text or INJECT_ANCHOR not in text:
        print(f'apply_failed=unexpected_state:{st}')
        return 2
    bak = backup()
    text = text.replace(OLD_RETURN, NEW_RETURN, 1)
    if INJECT_HELPER not in text:
        text = text.replace(INJECT_ANCHOR, INJECT_HELPER + INJECT_ANCHOR, 1)
    TARGET.write_text(text, encoding='utf-8')
    print('patched=true')
    print(f'backup={bak}')
    print(f'sha256={sha256_text(text)}')
    return 0


def do_status() -> int:
    text = read_target()
    print(f'state={state(text)}')
    print(f'target={TARGET}')
    print(f'sha256={sha256_text(text)}')
    return 0


def do_verify() -> int:
    text = read_target()
    st = state(text)
    print(f'state={st}')
    print(f'has_old={"yes" if OLD_RETURN in text else "no"}')
    print(f'has_new={"yes" if NEW_RETURN in text else "no"}')
    print(f'has_helper={"yes" if INJECT_HELPER in text else "no"}')
    return 0 if st == 'patched' else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('action', choices=['status', 'apply', 'verify'])
    args = ap.parse_args()
    if args.action == 'status':
        return do_status()
    if args.action == 'verify':
        return do_verify()
    return do_apply()


if __name__ == '__main__':
    raise SystemExit(main())

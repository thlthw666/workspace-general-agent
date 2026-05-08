#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic wrapper for SEM daily cron v2.

职责：
1. 运行 sem_promote_and_stitch.py
2. 无论是否有变更，都把同日执行结果追加到账本 `memory/YYYY-MM-DD.md`
3. 对 cron 返回保持静默语义：
   - 无变化 / 空输出 → NO_REPLY
   - 有变化 → 原样输出脚本 stdout
   - 失败 → ERROR: ...
"""
from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

WORKSPACE = Path('/root/.openclaw/workspace-general-agent')
SEM = WORKSPACE / 'scripts' / 'sem_promote_and_stitch.py'
TZ = ZoneInfo('Asia/Shanghai')


def _now() -> datetime:
    return datetime.now(TZ)


def _daily_path(now: datetime) -> Path:
    return WORKSPACE / 'memory' / f"{now.strftime('%Y-%m-%d')}.md"


def _append_daily(status: str, lines: list[str], returncode: int, stderr: str) -> None:
    now = _now()
    daily = _daily_path(now)
    daily.parent.mkdir(parents=True, exist_ok=True)

    body: list[str] = []
    body.append('\n\n## SEM Daily Writeback')
    body.append(f'- 时间: {now.strftime("%Y-%m-%d %H:%M:%S %Z")})')
    body.append(f'- 状态: {status}')
    body.append(f'- 返回码: {returncode}')
    body.append(f'- 脚本: `{SEM}`')
    if lines:
        body.append('- 输出摘要:')
        for line in lines[:10]:
            body.append(f'  - {line}')
    else:
        body.append('- 输出摘要: 无')
    if stderr:
        body.append('- stderr:')
        for line in stderr.splitlines()[:10]:
            body.append(f'  - {line}')

    with daily.open('a', encoding='utf-8') as f:
        f.write('\n'.join(body) + '\n')


def main() -> int:
    proc = subprocess.run(
        [sys.executable, str(SEM)],
        capture_output=True,
        text=True,
        cwd=str(WORKSPACE),
    )
    out = (proc.stdout or '').strip()
    err = (proc.stderr or '').strip()
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]

    if proc.returncode != 0:
        _append_daily('error', lines, proc.returncode or 1, err)
        print(f'ERROR: sem_promote_and_stitch.py failed: {err or out or proc.returncode}')
        return proc.returncode or 1

    if not lines:
        _append_daily('no_change', [], 0, err)
        print('NO_REPLY')
        return 0

    if lines[0] == 'NO_CHANGE':
        _append_daily('no_change', lines, 0, err)
        print('NO_REPLY')
        return 0

    _append_daily('changed', lines, 0, err)
    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

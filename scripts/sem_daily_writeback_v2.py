#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic wrapper for SEM daily cron v2."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

WORKSPACE = Path('/root/.openclaw/workspace-general-agent')
SEM = WORKSPACE / 'scripts' / 'sem_promote_and_stitch.py'


def main() -> int:
    proc = subprocess.run([sys.executable, str(SEM)], capture_output=True, text=True, cwd=str(WORKSPACE))
    out = (proc.stdout or '').strip()
    err = (proc.stderr or '').strip()
    if proc.returncode != 0:
        print(f'ERROR: sem_promote_and_stitch.py failed: {err or out or proc.returncode}')
        return proc.returncode or 1

    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    if not lines:
        print('NO_REPLY')
        return 0
    if lines[0] == 'NO_CHANGE':
        print('NO_REPLY')
        return 0

    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

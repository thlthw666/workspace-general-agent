#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

WORKSPACE = Path('/root/.openclaw/workspace-general-agent')

PLAN = {
    'archive/backups': [
        'AGENTS.md.bak.*',
    ],
    'archive/trash': [
        '.trash-*',
    ],
    'archive/root-artifacts': [
        'optimization-2.0-report.json',
        'system-orphan-report-*.json',
        'system-orphan-report-*.md',
        'skills_inventory_report.csv',
        'tmp_update_cache_config.py',
    ],
}


@dataclass(frozen=True)
class MovePlan:
    source: Path
    target: Path
    bucket: str


def expand_patterns(root: Path, patterns: Iterable[str]) -> list[Path]:
    found: list[Path] = []
    for pattern in patterns:
        found.extend(root.glob(pattern))
    unique = sorted({p for p in found if p.exists()}, key=lambda p: str(p))
    return unique


def unique_target(target: Path) -> Path:
    if not target.exists():
        return target
    stem = target.stem
    suffix = target.suffix
    parent = target.parent
    i = 1
    while True:
        candidate = parent / f'{stem}.dup{i}{suffix}'
        if not candidate.exists():
            return candidate
        i += 1


def build_plan(root: Path) -> list[MovePlan]:
    moves: list[MovePlan] = []
    for bucket, patterns in PLAN.items():
        target_dir = root / bucket
        for src in expand_patterns(root, patterns):
            if target_dir in src.parents:
                continue
            target = unique_target(target_dir / src.name)
            moves.append(MovePlan(source=src, target=target, bucket=bucket))
    return moves


def apply_plan(moves: list[MovePlan]) -> None:
    for item in moves:
        item.target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(item.source), str(item.target))


def render_text(moves: list[MovePlan], apply: bool) -> str:
    lines = []
    lines.append(f'mode: {"apply" if apply else "dry-run"}')
    lines.append(f'workspace: {WORKSPACE}')
    lines.append(f'moves: {len(moves)}')
    for item in moves:
        rel_src = item.source.relative_to(WORKSPACE)
        rel_dst = item.target.relative_to(WORKSPACE)
        lines.append(f'- [{item.bucket}] {rel_src} -> {rel_dst}')
    if not moves:
        lines.append('- nothing to move')
    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description='Archive safe workspace clutter into archive/.')
    parser.add_argument('--apply', action='store_true', help='Actually move files. Default is dry-run.')
    parser.add_argument('--json', action='store_true', help='Output JSON instead of plain text.')
    args = parser.parse_args()

    moves = build_plan(WORKSPACE)
    if args.apply:
        apply_plan(moves)

    if args.json:
        payload = {
            'mode': 'apply' if args.apply else 'dry-run',
            'workspace': str(WORKSPACE),
            'moves': [
                {
                    'bucket': item.bucket,
                    'source': str(item.source.relative_to(WORKSPACE)),
                    'target': str(item.target.relative_to(WORKSPACE)),
                }
                for item in moves
            ],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_text(moves, args.apply))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

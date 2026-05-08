#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic memory evolution autopilot v2.

- Reads yesterday's daily memory from 6 workspaces
- Promotes a small set of durable items to MEMORY.md with semantic de-dup
- Syncs sanitized reusable items to shared-memory/global-decisions.md
- Runs lifecycle maintenance and memory analyze/optional optimize
- Appends a summary block to general-agent daily memory using append mode only
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

BASE = Path('/root/.openclaw')
GENERAL = BASE / 'workspace-general-agent'
WORKSPACES = [
    GENERAL,
    BASE / 'workspace-cognitive-agent',
    BASE / 'workspace-stock-analyst-agent',
    BASE / 'workspace-tech-explorer-agent',
    BASE / 'workspace-trend-agent',
    BASE / 'workspace-writer-agent',
]
SHARED = BASE / 'shared-memory' / 'global-decisions.md'


def shanghai_today() -> dt.date:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()


def default_target_date() -> str:
    return (shanghai_today() - dt.timedelta(days=1)).isoformat()


def norm(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r'`[^`]*`', '', s)
    s = re.sub(r'https?://\S+', '', s)
    s = re.sub(r'[^\w\u4e00-\u9fff]+', '', s)
    return s


def is_dup(item: str, existing_text: str, existing_lines: List[str]) -> bool:
    ni = norm(item)
    if not ni:
        return True
    if ni in norm(existing_text):
        return True
    for ln in existing_lines:
        nln = norm(ln)
        if not nln:
            continue
        if ni == nln:
            return True
        if difflib.SequenceMatcher(None, ni, nln).ratio() >= 0.9:
            return True
    return False


def extract_items(ws_name: str, daily_text: str) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {'DEC': [], 'PREF': [], 'FACT': [], 'POLICY': []}
    if not daily_text:
        return out

    # 1) Prefer explicit durable update blocks if present.
    current = None
    for raw in daily_text.splitlines():
        line = raw.strip()
        m = re.match(r'^###\s+(DEC|PREF|FACT|POLICY)\s*$', line)
        if m:
            current = m.group(1)
            continue
        if line.startswith('## ') and not line.startswith('### '):
            current = None
        if current and line.startswith('- '):
            out[current].append(line[2:].strip())

    # 2) Lightweight generic extraction fallback.
    if not any(out.values()):
        for raw in daily_text.splitlines():
            line = raw.strip()
            if not line.startswith('- '):
                continue
            text = line[2:].strip()
            if any(x in text for x in ['Heartbeat', 'trigger', 'shared_soul_guard', 'memory-analyze', '上下文', 'flush', 'cron 仍有', 'cron 里仍有']):
                continue
            if any(k in text for k in ['用户明确', '用户要求', '用户决策', '已确定', '锁定为', '必须', '默认']):
                out['POLICY'].append(text)
            elif any(k in text for k in ['偏好', '喜欢', '倾向', '要求：']):
                out['PREF'].append(text)
            elif any(k in text for k in ['已完成', '已修复', '已交付', '当前', '已将']):
                out['FACT'].append(text)

    # 3) Workspace-specific high-confidence patterns seen in practice.
    if ws_name == 'workspace-general-agent':
        if '结构化提问五层' in daily_text and '拓扑网络化主动服务四原则' in daily_text:
            out['POLICY'].append('全代理默认采用“结构化提问五层协议 + 拓扑网络化主动服务四原则 + 默认交付四件套（节点地图/传导路径/失效条件/下一轮提问）”作为服务基线。')
        if '卡片宪法' in daily_text and '知识折叠器' in daily_text:
            out['DEC'].append('知识卡片萃取链路后续按“知识折叠器”方向重构，而不是继续维持摘要器架构。')

    # intra-category dedup
    for k, arr in out.items():
        seen = set()
        cleaned = []
        for it in arr:
            ni = norm(it)
            if ni and ni not in seen:
                seen.add(ni)
                cleaned.append(it)
        out[k] = cleaned
    return out


def append_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8') as f:
        f.write(text)


def run(cmd: List[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(cwd) if cwd else None)


def cleanup_flush_history(memory_dir: Path, keep_days: int = 7) -> int:
    """保留最近 keep_days 天的 flush 记录，其余截断。返回删除的条目数。"""
    fh = memory_dir / 'flush-history.md'
    if not fh.exists():
        return 0
    content = fh.read_text(encoding='utf-8')
    cutoff = (dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date() - dt.timedelta(days=keep_days)).isoformat()
    lines = content.splitlines(keepends=True)
    # 找到第一个 >= cutoff 的 ## 2026-xx 标题行
    keep_from = None
    for i, line in enumerate(lines):
        m = re.match(r'^## (2026-\d{2}-\d{2})', line)
        if m and m.group(1) >= cutoff:
            keep_from = i
            break
    if keep_from is None:
        return 0
    removed = sum(1 for l in lines[:keep_from] if re.match(r'^## 2026-', l))
    header_lines = [l for l in lines[:keep_from] if not re.match(r'^## 2026-', l)]
    new_content = ''.join(header_lines) + ''.join(lines[keep_from:])
    fh.write_text(new_content, encoding='utf-8')
    return removed



def merge_daily_fragments(memory_dir: Path) -> int:
    """合并同一天的多个碎片文件（如 2026-03-20-0058.md）到主日期文件。返回合并数。"""
    merged = 0
    fragment_re = re.compile(r'^(\d{4}-\d{2}-\d{2})-\d{4}\.md$')
    by_date: Dict[str, List[Path]] = {}
    for f in sorted(memory_dir.glob('*.md')):
        m = fragment_re.match(f.name)
        if m:
            by_date.setdefault(m.group(1), []).append(f)
    for date_s, frags in by_date.items():
        main_file = memory_dir / f'{date_s}.md'
        for frag in frags:
            frag_content = frag.read_text(encoding='utf-8').strip()
            if not frag_content:
                frag.unlink()
                continue
            if main_file.exists():
                existing = main_file.read_text(encoding='utf-8')
                main_file.write_text(existing.rstrip() + "\n\n" + frag_content + "\n", encoding="utf-8")
            else:
                frag.rename(main_file)
                continue
            frag.unlink()
            merged += 1
    return merged

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', default=default_target_date(), help='Target daily memory date in Asia/Shanghai, default=yesterday')
    args = ap.parse_args()
    date_s = args.date

    summary = {}
    shared_new = []
    shared_text = SHARED.read_text(encoding='utf-8') if SHARED.exists() else '# Global Decisions\n\n- 待补充\n'
    shared_lines = [ln.strip('- ').strip() for ln in shared_text.splitlines() if ln.strip().startswith('-')]

    total_new = 0
    for ws in WORKSPACES:
        ws_name = ws.name
        mem_path = ws / 'MEMORY.md'
        day_path = ws / 'memory' / f'{date_s}.md'
        mem_text = mem_path.read_text(encoding='utf-8') if mem_path.exists() else ''
        day_text = day_path.read_text(encoding='utf-8') if day_path.exists() else ''
        existing_lines = [ln.strip('- ').strip() for ln in mem_text.splitlines() if ln.strip().startswith('-')]
        extracted = extract_items(ws_name, day_text)

        new_items: Dict[str, List[str]] = {k: [] for k in ['DEC', 'PREF', 'FACT', 'POLICY']}
        for cat, items in extracted.items():
            for it in items:
                if not is_dup(it, mem_text, existing_lines):
                    new_items[cat].append(it)

        added = sum(len(v) for v in new_items.values())
        total_new += added
        summary[ws_name] = {'read_today': day_path.exists(), 'read_memory': mem_path.exists(), 'new_count': added, 'new_items': new_items}

        if added and mem_path.exists():
            block = [f'\n\n## Durable Updates ({date_s})']
            for cat in ['DEC', 'PREF', 'FACT', 'POLICY']:
                if new_items[cat]:
                    block.append(f'\n### {cat}')
                    for it in new_items[cat]:
                        block.append(f'- {it}')
                        if cat in ('DEC', 'POLICY'):
                            sanitized = re.sub(r'https?://\S+', '[link]', it).replace('6 个代理', '多代理')
                            line = f'[{date_s}] [{cat}] {sanitized}（source={ws_name}）'
                            if not is_dup(line, shared_text, shared_lines):
                                shared_new.append(line)
            append_text(mem_path, '\n'.join(block) + '\n')

    if shared_new:
        add = []
        if '## ' + date_s + ' 新增' not in shared_text:
            add.append(f'\n## {date_s} 新增')
        for item in shared_new:
            add.append(f'- {item}')
        append_text(SHARED, '\n'.join(add) + '\n')

    lifecycle = run([sys.executable, str(GENERAL / 'scripts' / 'memory_lifecycle_maintenance.py'), '--archive-days', '30'], cwd=GENERAL)
    if lifecycle.returncode != 0:
        print('ERROR: memory_lifecycle_maintenance failed')
        print((lifecycle.stderr or lifecycle.stdout).strip())
        return 1

    analyze = run([sys.executable, 'analyze.py', '--date', date_s], cwd=BASE / 'skills' / 'memory-optimizer')
    if analyze.returncode != 0:
        print('ERROR: memory-optimizer analyze failed')
        print((analyze.stderr or analyze.stdout).strip())
        return 1

    optimize_ran = False
    if '无需优化' not in (analyze.stdout or ''):
        optimize = run([sys.executable, 'optimize.py', '--date', date_s], cwd=BASE / 'skills' / 'memory-optimizer')
        if optimize.returncode != 0:
            print('ERROR: memory-optimizer optimize failed')
            print((optimize.stderr or optimize.stdout).strip())
            return 1
        optimize_ran = True

    # 清理 flush-history（保留7天）
    flush_removed = cleanup_flush_history(GENERAL / "memory")
    # 合并同天碎片文件
    frags_merged = merge_daily_fragments(GENERAL / "memory")

    report = {
        'date': date_s,
        'workspace_summary': summary,
        'shared_new_count': len(shared_new),
        'optimize_ran': optimize_ran,
        'lifecycle_tail': (lifecycle.stdout or '').strip().splitlines()[-8:],
    }

    run_block = [
        f"\n## [cron:v2] memory-evolution-autopilot ({dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S CST')})",
        f"- 目标日期: {date_s}",
        f"- 新增 durable 条目总数: {total_new}",
        f"- 共享层新增: {len(shared_new)}",
        f"- lifecycle maintenance: success",
        f"- memory-optimizer: analyze success{'；已执行 optimize' if optimize_ran else '；无需 optimize'}",
        '- 工作区摘要:'
    ]
    for ws_name, data in summary.items():
        run_block.append(f"  - {ws_name}: today={data['read_today']} memory={data['read_memory']} new={data['new_count']}")
    append_text(GENERAL / 'memory' / f'{date_s}.md', '\n'.join(run_block) + '\n')

    print('NO_REPLY')
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())



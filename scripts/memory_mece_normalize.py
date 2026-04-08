#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

TZ = dt.timezone(dt.timedelta(hours=8))
TODAY = dt.datetime.now(TZ).date()
BASE = Path('/root/.openclaw')
WORKSPACES = [
    BASE / 'workspace-general-agent',
    BASE / 'workspace-cognitive-agent',
    BASE / 'workspace-stock-analyst-agent',
    BASE / 'workspace-tech-explorer-agent',
    BASE / 'workspace-trend-agent',
    BASE / 'workspace-writer-agent',
]
SHARED = BASE / 'shared-memory'
DATE_RE = re.compile(r'(20\d{2}-\d{2}-\d{2})')
DAILY_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})\.md$')
FRAGMENT_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})-(\d{4})\.md$')
MEMORY_PROCEDURAL_MARKER = '## P-MEM-2026-04-08-01 Local Memory MECE Boundary'
MEMORY_INDEX_MARKER = '## I-MEM-2026-04-08-01 Memory Audit Anchors'
SHARED_PROCEDURAL_MARKER = '## P-2026-04-08-01 Cross-Agent Memory MECE Normalization'
SHARED_INDEX_MARKER = '## I-2026-04-08-01 Memory MECE Rollup Anchors'


@dataclass
class WorkspaceResult:
    workspace: str
    report_path: str
    changed_files: List[str] = field(default_factory=list)
    fragment_total: int = 0
    fragments_merged: int = 0
    fragments_already_present: int = 0
    fragments_archived: int = 0
    daily_count: int = 0
    auxiliary_count: int = 0
    lifecycle_changed: int = 0
    core_missing: List[str] = field(default_factory=list)
    auxiliary_files: List[str] = field(default_factory=list)
    archived_fragment_paths: List[str] = field(default_factory=list)
    abstract_entries: int = 0
    lifecycle_counts: Dict[str, int] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)


def now_ts() -> str:
    return dt.datetime.now(TZ).strftime('%Y-%m-%d %H:%M:%S %z')


def infer_date(path: Path) -> dt.date:
    m = DATE_RE.search(path.name)
    if m:
        try:
            return dt.date.fromisoformat(m.group(1))
        except ValueError:
            pass
    return dt.datetime.fromtimestamp(path.stat().st_mtime, TZ).date()


def classify_lifecycle(file_date: dt.date) -> str:
    age = (TODAY - file_date).days
    if age <= 2:
        return 'P0'
    if age <= 14:
        return 'P1'
    return 'P2'


def normalize_text(s: str) -> str:
    s = s.replace('\r\n', '\n')
    s = re.sub(r'\s+', '', s)
    return s.strip().lower()


def remove_leading_meta(content: str) -> str:
    lines = content.splitlines()
    idx = 0
    while idx < len(lines):
        s = lines[idx].strip()
        if s.startswith('tags:') or s.startswith('lifecycle:') or s == '---':
            idx += 1
            continue
        if not s:
            idx += 1
            continue
        break
    return '\n'.join(lines[idx:]).strip()


def record_change(changed: List[str], path: Path, workspace: Path) -> None:
    rel = str(path.relative_to(workspace))
    if rel not in changed:
        changed.append(rel)


def upsert_header(content: str, lifecycle: str) -> Tuple[str, bool]:
    original = content
    lines = content.splitlines(keepends=False)
    scan_limit = min(10, len(lines))
    tags_idx = None
    lifecycle_idx = None
    for i in range(scan_limit):
        s = lines[i].strip()
        if s.startswith('tags:'):
            tags_idx = i
        if s.startswith('lifecycle:'):
            lifecycle_idx = i
        if s.startswith('#') and i > 0:
            break

    lifecycle_tag = f'lifecycle:{lifecycle}'

    def normalize_tags(raw: str) -> str:
        raw = raw.strip()
        if not raw.startswith('tags:'):
            return f'tags: [memory, {lifecycle_tag}]'
        body = raw[len('tags:'):].strip()
        if body.startswith('[') and body.endswith(']'):
            items = [x.strip() for x in body[1:-1].split(',') if x.strip()]
            items = [x for x in items if not x.lower().startswith('lifecycle:')]
            if lifecycle_tag not in items:
                items.append(lifecycle_tag)
            if 'memory' not in items:
                items.insert(0, 'memory')
            return 'tags: [' + ', '.join(items) + ']'
        return f'tags: [memory, {lifecycle_tag}]'

    if tags_idx is None:
        insertion = [f'tags: [memory, {lifecycle_tag}]', f'lifecycle: {lifecycle}', '']
        lines = insertion + lines
    else:
        lines[tags_idx] = normalize_tags(lines[tags_idx])
        if lifecycle_idx is None:
            lines.insert(tags_idx + 1, f'lifecycle: {lifecycle}')
        else:
            lines[lifecycle_idx] = f'lifecycle: {lifecycle}'

    seen = False
    cleaned = []
    for ln in lines:
        if ln.strip().startswith('lifecycle:'):
            if seen:
                continue
            seen = True
            cleaned.append(f'lifecycle: {lifecycle}')
        else:
            cleaned.append(ln)

    updated = '\n'.join(cleaned).rstrip() + '\n'
    return updated, updated != original


def first_summary_line(path: Path) -> str:
    text = path.read_text(encoding='utf-8', errors='ignore')
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.startswith('tags:') or s.startswith('lifecycle:'):
            continue
        if s.startswith('#'):
            s = s.lstrip('#').strip()
        return s[:120]
    return '(empty)'


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def append_unique_block(main_path: Path, fragment_name: str, fragment_body: str, dry_run: bool) -> bool:
    existing = main_path.read_text(encoding='utf-8') if main_path.exists() else ''
    normalized_fragment = normalize_text(fragment_body)
    if normalized_fragment and normalized_fragment in normalize_text(existing):
        return False

    if not main_path.exists():
        date_s = fragment_name[:10]
        scaffold = f'# {date_s}\n\n'
        if not dry_run:
            ensure_parent(main_path)
            main_path.write_text(scaffold, encoding='utf-8')
        existing = scaffold

    block = (
        f'\n\n## Imported Fragment `{fragment_name}`\n'
        f'- source: `memory/{fragment_name}`\n\n'
        f'{fragment_body.strip()}\n'
    )
    if not dry_run:
        main_path.write_text(existing.rstrip() + block, encoding='utf-8')
    return True


def write_memory_abstract(memory_dir: Path, entries: List[Tuple[str, str, str, str, str]], dry_run: bool) -> None:
    now = now_ts()
    counts = {'P0': 0, 'P1': 0, 'P2': 0}
    daily = 0
    auxiliary = 0
    for name, kind, lifecycle, _, _ in entries:
        counts[lifecycle] += 1
        if kind == 'daily':
            daily += 1
        else:
            auxiliary += 1
    lines = [
        '# Memory Abstract Index',
        f'updated_at: {now}',
        f'total: {len(entries)} | daily: {daily} | auxiliary: {auxiliary} | P0: {counts["P0"]} | P1: {counts["P1"]} | P2: {counts["P2"]}',
        '',
        '## Daily Entries',
    ]
    for name, kind, lifecycle, date_s, summary in [e for e in entries if e[1] == 'daily']:
        lines.append(f'- `{name}` | {lifecycle} | {date_s} | {summary}')
    lines.extend(['', '## Auxiliary Entries'])
    for name, kind, lifecycle, date_s, summary in [e for e in entries if e[1] == 'auxiliary']:
        lines.append(f'- `{name}` | {lifecycle} | {date_s} | {summary}')
    if not dry_run:
        (memory_dir / '.abstract').write_text('\n'.join(lines).rstrip() + '\n', encoding='utf-8')


def write_shared_pointer(memory_dir: Path, workspace: Path, report_path: Path, dry_run: bool) -> None:
    pointer = memory_dir / 'shared-memory-pointer.md'
    content = f'''tags: [memory, shared, lifecycle:P1]
lifecycle: P1

# Shared Memory Pointer

- Workspace: `{workspace.name}`
- Shared path: `{SHARED}`
- Shared abstract: `{SHARED / '.abstract'}`
- Shared index: `{SHARED / 'Index.md'}`
- Local audit report: `{report_path}`
- Rule: 跨代理稳定且去敏后的结论进入 shared-memory；原始上下文、碎片记录与执行细节保留在本地 memory/ 与 memory-system/。
- Fragment policy: `YYYY-MM-DD-HHMM.md` 先并入同日主文件，再归档到 `memory/archive/merged-fragments/YYYY-MM/`。
'''
    if not dry_run:
        pointer.write_text(content, encoding='utf-8')


def append_if_missing(path: Path, marker: str, block: str, dry_run: bool) -> bool:
    text = path.read_text(encoding='utf-8') if path.exists() else ''
    if marker in text:
        return False
    new_text = text.rstrip() + '\n\n' + block.strip() + '\n'
    if not dry_run:
        path.write_text(new_text, encoding='utf-8')
    return True


def build_workspace_report(ws: Path, result: WorkspaceResult) -> str:
    missing = '无' if not result.core_missing else '、'.join(result.core_missing)
    aux = '、'.join(result.auxiliary_files) if result.auxiliary_files else '无'
    archived = '\n'.join(f'- `{p}`' for p in result.archived_fragment_paths[:20]) or '- 无'
    notes = '\n'.join(f'- {n}' for n in result.notes) or '- 无'
    changed = '\n'.join(f'- `{p}`' for p in result.changed_files[:80]) or '- 无'
    return f'''# Memory MECE Audit Report — {ws.name}

- generated_at: {now_ts()}
- workspace: `{ws}`
- memory_dir: `{ws / 'memory'}`
- report_scope: 碎片归并 / lifecycle 修正 / .abstract 重建 / shared pointer 校准 / memory-system 四件套与边界检查

## Summary
- daily_files: {result.daily_count}
- auxiliary_files: {result.auxiliary_count}
- fragment_total: {result.fragment_total}
- fragments_merged: {result.fragments_merged}
- fragments_already_present: {result.fragments_already_present}
- fragments_archived: {result.fragments_archived}
- lifecycle_changed: {result.lifecycle_changed}
- abstract_entries: {result.abstract_entries}
- lifecycle_distribution: {json.dumps(result.lifecycle_counts, ensure_ascii=False)}

## Memory-System Core Check
- missing_core_files: {missing}
- checked_files: `memory-system/About.md`, `memory-system/Evolution-Rules.md`, `memory-system/Growth-Log.abstract.md`, `memory-system/Observations.md`, `memory-system/Index.md`, `memory-system/Procedural.md`

## Boundary Notes
- Daily 原始事实层：`memory/YYYY-MM-DD.md`
- Durable 稳定记忆层：`MEMORY.md`
- Procedural 规则层：`memory-system/Procedural.md` / `memory-system/Evolution-Rules.md`
- Index 索引层：`memory-system/Index.md`
- Shared 共享层：`/root/.openclaw/shared-memory/`
- Auxiliary 本地运行附件：{aux}

## Fragment Archive
{archived}

## Changed Files
{changed}

## Notes
{notes}
'''


def process_workspace(ws: Path, dry_run: bool = False) -> WorkspaceResult:
    memory_dir = ws / 'memory'
    report_dir = ws / 'reports' / 'memory-mece'
    report_path = report_dir / f'memory-mece-audit-{TODAY.isoformat()}.md'
    result = WorkspaceResult(workspace=ws.name, report_path=str(report_path))

    memory_dir.mkdir(parents=True, exist_ok=True)
    core = ['About.md', 'Evolution-Rules.md', 'Growth-Log.abstract.md', 'Observations.md', 'Index.md', 'Procedural.md']
    ms_dir = ws / 'memory-system'
    result.core_missing = [c for c in core if not (ms_dir / c).exists()]

    md_files = sorted(memory_dir.glob('*.md'))
    fragments_by_date: Dict[str, List[Path]] = {}
    main_daily_names = set()
    auxiliary_files = []
    for path in md_files:
        if DAILY_RE.match(path.name):
            main_daily_names.add(path.name)
        elif FRAGMENT_RE.match(path.name):
            fragments_by_date.setdefault(path.name[:10], []).append(path)
        else:
            auxiliary_files.append(path.name)
    result.fragment_total = sum(len(v) for v in fragments_by_date.values())

    # Merge fragments conservatively into same-day main files, archive originals.
    for date_s, frags in sorted(fragments_by_date.items()):
        main_path = memory_dir / f'{date_s}.md'
        merged_any_for_date = False
        for frag in sorted(frags):
            body = remove_leading_meta(frag.read_text(encoding='utf-8', errors='ignore'))
            if not body.strip():
                archive_target = memory_dir / 'archive' / 'merged-fragments' / date_s[:7] / frag.name
                result.fragments_archived += 1
                result.archived_fragment_paths.append(str(archive_target.relative_to(ws)))
                if not dry_run:
                    ensure_parent(archive_target)
                    shutil.move(str(frag), str(archive_target))
                record_change(result.changed_files, archive_target, ws)
                continue
            added = append_unique_block(main_path, frag.name, body, dry_run=dry_run)
            if added:
                result.fragments_merged += 1
                merged_any_for_date = True
                record_change(result.changed_files, main_path, ws)
            else:
                result.fragments_already_present += 1
            archive_target = memory_dir / 'archive' / 'merged-fragments' / date_s[:7] / frag.name
            result.fragments_archived += 1
            result.archived_fragment_paths.append(str(archive_target.relative_to(ws)))
            if not dry_run:
                ensure_parent(archive_target)
                shutil.move(str(frag), str(archive_target))
            record_change(result.changed_files, archive_target, ws)
        if merged_any_for_date and f'{date_s}.md' not in main_daily_names:
            main_daily_names.add(f'{date_s}.md')

    # Normalize lifecycle headers for top-level md files after fragment moves.
    top_level_md = sorted(memory_dir.glob('*.md'))
    lifecycle_counts = {'P0': 0, 'P1': 0, 'P2': 0}
    entries: List[Tuple[str, str, str, str, str]] = []
    for path in top_level_md:
        kind = 'daily' if DAILY_RE.match(path.name) else 'auxiliary'
        file_date = infer_date(path)
        lifecycle = classify_lifecycle(file_date)
        lifecycle_counts[lifecycle] += 1
        original = path.read_text(encoding='utf-8', errors='ignore')
        updated, changed = upsert_header(original, lifecycle)
        if changed:
            result.lifecycle_changed += 1
            if not dry_run:
                path.write_text(updated, encoding='utf-8')
            record_change(result.changed_files, path, ws)
        entries.append((path.name, kind, lifecycle, file_date.isoformat(), first_summary_line(path)))

    entries.sort(key=lambda x: (x[1] != 'daily', x[0]))
    write_memory_abstract(memory_dir, entries, dry_run=dry_run)
    record_change(result.changed_files, memory_dir / '.abstract', ws)

    write_shared_pointer(memory_dir, ws, report_path, dry_run=dry_run)
    record_change(result.changed_files, memory_dir / 'shared-memory-pointer.md', ws)

    # Procedural boundary anchor
    procedural_block = f'''{MEMORY_PROCEDURAL_MARKER}
- **Condition**: 对本工作区做记忆整理、召回前置或跨轮收口时。
- **Goal**: 保持 Daily / Durable / Procedural / Index / Shared 分层清晰，不把碎片会话直接堆进长期记忆。
- **Recipe**:
  1. `memory/YYYY-MM-DD.md` 只放当天原始事实、阶段结果、checkpoint 与阻塞；
  2. `MEMORY.md` 只收稳定偏好、长期决策、长期有效事实；
  3. `memory-system/Procedural.md` / `Evolution-Rules.md` 只收可复用 SOP 与纠错规则；
  4. `memory-system/Index.md` 只登记链接、路径、ID、报告锚点；
  5. `YYYY-MM-DD-HHMM.md` 碎片先并入同日主文件，再归档到 `memory/archive/merged-fragments/YYYY-MM/`；
  6. `dream-log.md` / `working-buffer.md` / `flush-history.md` / `daily_learnings.md` 这类运行附件只留本地辅助层，不直接晋升到 Durable。
- **Delivery**: 本地 `memory/.abstract`、`shared-memory-pointer.md` 与审计报告可单点说明记忆边界。'''
    if (ms_dir / 'Procedural.md').exists() and append_if_missing(ms_dir / 'Procedural.md', MEMORY_PROCEDURAL_MARKER, procedural_block, dry_run=dry_run):
        record_change(result.changed_files, ms_dir / 'Procedural.md', ws)
        result.notes.append('已写入本地 memory MECE boundary procedural 规则。')

    index_block = f'''{MEMORY_INDEX_MARKER}
- **Local Abstract**: `{memory_dir / '.abstract'}`
- **Shared Pointer**: `{memory_dir / 'shared-memory-pointer.md'}`
- **Audit Report**: `{report_path}`
- **Fragment Archive Root**: `{memory_dir / 'archive' / 'merged-fragments'}`
- **Shared Rollup**: `{SHARED / f'memory-mece-rollup-{TODAY.isoformat()}.md'}`'''
    if (ms_dir / 'Index.md').exists() and append_if_missing(ms_dir / 'Index.md', MEMORY_INDEX_MARKER, index_block, dry_run=dry_run):
        record_change(result.changed_files, ms_dir / 'Index.md', ws)
        result.notes.append('已写入本地 audit/index 锚点。')

    result.daily_count = sum(1 for e in entries if e[1] == 'daily')
    result.auxiliary_count = sum(1 for e in entries if e[1] == 'auxiliary')
    result.auxiliary_files = sorted([e[0] for e in entries if e[1] == 'auxiliary'])
    result.abstract_entries = len(entries)
    result.lifecycle_counts = lifecycle_counts

    report_text = build_workspace_report(ws, result)
    if not dry_run:
        ensure_parent(report_path)
        report_path.write_text(report_text, encoding='utf-8')
    record_change(result.changed_files, report_path, ws)
    return result


def write_shared_rollup(results: List[WorkspaceResult], dry_run: bool = False) -> Tuple[Path, Path, List[str]]:
    rollup_path = SHARED / f'memory-mece-rollup-{TODAY.isoformat()}.md'
    shared_changed: List[str] = []
    workspace_lines = []
    for r in results:
        workspace_lines.append(
            f'- `{r.workspace}` | merged={r.fragments_merged} | archived={r.fragments_archived} | daily={r.daily_count} | aux={r.auxiliary_count} | report=`{r.report_path}`'
        )
    rollup = f'''# Cross-Agent Memory MECE Rollup ({TODAY.isoformat()})

- generated_at: {now_ts()}
- scope: 6 个代理工作区 + shared-memory 去敏收口
- principle: 历史 daily 视为原始事实层；先归并碎片、重建摘要、校准边界，再把跨代理稳定结论落到 shared-memory。

## Workspace Summary
{chr(10).join(workspace_lines)}

## Shared-Layer Decisions
- 共享层只保存去敏后的稳定规则、流程与索引；不复制原始对话或完整 session 摘要。
- 本轮统一碎片归档口径：`memory/archive/merged-fragments/YYYY-MM/`。
- 本轮统一边界口径：Daily → `memory/YYYY-MM-DD.md`；Durable → `MEMORY.md`；Procedural → `memory-system/Procedural.md` / `Evolution-Rules.md`；Index → `memory-system/Index.md`；Shared → `/root/.openclaw/shared-memory/`。
- 运行附件（如 `dream-log.md`、`working-buffer.md`、`flush-history.md`、`daily_learnings.md`）保留在本地辅助层，不直接晋升共享层。
'''
    if not dry_run:
        rollup_path.write_text(rollup, encoding='utf-8')
    shared_changed.append(str(rollup_path.relative_to(SHARED)))

    shared_proc = SHARED / 'Procedural.md'
    proc_block = f'''{SHARED_PROCEDURAL_MARKER}
- **Condition**: 对多个代理做记忆治理、shared 收口或跨代理召回前置时。
- **Goal**: 保持跨代理记忆 MECE：共享层只放去敏后的稳定规则与索引，不把局部 session 噪声写进 shared-memory。
- **Recipe**:
  1. 先在各 workspace 合并 `YYYY-MM-DD-HHMM.md` 碎片到同日主文件；
  2. 原碎片统一归档到 `memory/archive/merged-fragments/YYYY-MM/`；
  3. 重建各自 `memory/.abstract` 与 `shared-memory-pointer.md`；
  4. 本地 Procedural / Index 记录 audit 锚点；
  5. shared-memory 只同步跨代理稳定边界与 rollup 结论，不复制本地 session 正文。'''
    if append_if_missing(shared_proc, SHARED_PROCEDURAL_MARKER, proc_block, dry_run=dry_run):
        shared_changed.append('Procedural.md')

    shared_index = SHARED / 'Index.md'
    index_block = f'''{SHARED_INDEX_MARKER}
- **Rollup Report**: `{rollup_path}`
- **Workspace Audit Root**: `/root/.openclaw/workspace-*/reports/memory-mece/`
- **Local Abstract Pattern**: `/root/.openclaw/workspace-*/memory/.abstract`
- **Local Shared Pointer Pattern**: `/root/.openclaw/workspace-*/memory/shared-memory-pointer.md`'''
    if append_if_missing(shared_index, SHARED_INDEX_MARKER, index_block, dry_run=dry_run):
        shared_changed.append('Index.md')

    # Rebuild shared .abstract for top-level markdown only.
    top_level_md = sorted([p for p in SHARED.glob('*.md') if p.name != '.abstract'])
    lines = ['# Shared Memory Abstract', f'updated_at: {now_ts()}', f'total: {len(top_level_md)}', '', '## Files']
    for p in top_level_md:
        lines.append(f'- `{p.name}` | {first_summary_line(p)}')
    if not dry_run:
        (SHARED / '.abstract').write_text('\n'.join(lines).rstrip() + '\n', encoding='utf-8')
    shared_changed.append('.abstract')

    manifest_path = BASE / 'workspace-general-agent' / 'reports' / 'memory-mece' / f'memory-mece-manifest-{TODAY.isoformat()}.json'
    manifest = {
        'generated_at': now_ts(),
        'today': TODAY.isoformat(),
        'workspace_results': [r.__dict__ for r in results],
        'shared_changed': shared_changed,
        'shared_rollup': str(rollup_path),
    }
    if not dry_run:
        ensure_parent(manifest_path)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return rollup_path, manifest_path, shared_changed


def main() -> int:
    ap = argparse.ArgumentParser(description='Cross-agent memory MECE normalizer')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    results = [process_workspace(ws, dry_run=args.dry_run) for ws in WORKSPACES]
    rollup_path, manifest_path, shared_changed = write_shared_rollup(results, dry_run=args.dry_run)

    summary = {
        'dry_run': args.dry_run,
        'today': TODAY.isoformat(),
        'workspace_reports': {r.workspace: r.report_path for r in results},
        'shared_rollup': str(rollup_path),
        'manifest': str(manifest_path),
        'shared_changed': shared_changed,
        'fragments_total': sum(r.fragment_total for r in results),
        'fragments_merged': sum(r.fragments_merged for r in results),
        'fragments_archived': sum(r.fragments_archived for r in results),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

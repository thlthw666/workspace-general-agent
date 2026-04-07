#!/usr/bin/env python3
import argparse
import copy
import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Dict, List, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_WORKSPACE = SCRIPT_DIR.parent
SHARED_MEM_DIR = Path('/root/.openclaw/shared-memory')
CONTRACT_PATH = DEFAULT_WORKSPACE / 'memory-system' / 'templates' / 'dream-extraction-contract.json'

INDEX_PATTERNS = {
    'url': r'https?://[^\s)>"]+',
    'open_id': r'ou_[A-Za-z0-9]+',
    'chat_id': r'oc_[A-Za-z0-9]+',
    'thread_id': r'omt_[A-Za-z0-9]+',
    'event_id': r'evt_[A-Za-z0-9]+',
    'app_token': r'\b[A-Za-z0-9]{20,}\b',
    'path': r'/(?:[\w.-]+/)*[\w.-]+'
}

PROMOTION_KEYWORDS = [
    '规则', '默认', '必须', '流程', '策略', '触发', '协议', 'SOP',
    '已完成', '用户明确要求', '长期', '固定', '约定', '闭环'
]


def resolve_workspace(workspace=None):
    if workspace:
        return Path(workspace)
    env_workspace = os.environ.get('OPENCLAW_WORKSPACE')
    if env_workspace:
        return Path(env_workspace)
    return DEFAULT_WORKSPACE


def load_contract() -> Dict:
    if CONTRACT_PATH.exists():
        return json.loads(CONTRACT_PATH.read_text(encoding='utf-8'))
    return {
        'meta': {
            'allowed_actions': ['dedupe', 'compress', 'promote', 'archive'],
            'promotion_gate': ['repeatedly_verified', 'cross_task_reusable', 'stable_rule_or_sop', 'high_value_index_entity']
        },
        'shared': {'procedural': [], 'index': []},
        'local': {'procedural': [], 'index': []},
        'discarded': []
    }


def get_recent_logs(workspace: Path, days: int = 2) -> List[Tuple[Path, str]]:
    now = dt.datetime.now()
    logs = []
    for offset in range(days):
        day = (now - dt.timedelta(days=offset)).strftime('%Y-%m-%d')
        log_file = workspace / 'memory' / f'{day}.md'
        if log_file.exists():
            logs.append((log_file, log_file.read_text(encoding='utf-8', errors='ignore')))
    return logs


def get_recent_trace_files(workspace: Path, limit: int = 10) -> List[Tuple[Path, Dict]]:
    trace_dir = workspace / 'tasks' / 'workflow-traces'
    if not trace_dir.exists():
        return []
    paths = sorted(trace_dir.glob('*.json'), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    result = []
    for path in paths:
        try:
            result.append((path, json.loads(path.read_text(encoding='utf-8'))))
        except Exception:
            continue
    return result


def looks_promotable(line: str) -> bool:
    if len(line.strip()) < 8:
        return False
    return any(k.lower() in line.lower() for k in PROMOTION_KEYWORDS)


def looks_shared(line: str) -> bool:
    return any(k in line for k in ['全代理', '跨代理', 'shared', '所有代理'])


def to_procedural_entry(scope_prefix: str, source: str, line: str, counter: int) -> str:
    title = re.sub(r'^[\-\*\d\.\s]+', '', line).strip()
    title = re.sub(r'[`“”"]', '', title)[:48] or f'Rule-{counter}'
    return (
        f'## {scope_prefix}-{dt.datetime.now().strftime("%Y-%m-%d")}-{counter:02d} {title}\n'
        f'- Trigger: extracted from {source}\n'
        f'- Goal: preserve a stable reusable rule / SOP\n'
        f'- Evidence: {line.strip()}\n'
        f'- Recipe:\n'
        f'  1. Recall this rule before similar tasks.\n'
        f'  2. Reuse only after verification.\n'
    )


def extract_index_entries(text: str, source: str) -> List[str]:
    entries = []
    seen = set()
    for kind, pattern in INDEX_PATTERNS.items():
        for match in re.findall(pattern, text):
            value = match.strip()
            key = (kind, value)
            if key in seen:
                continue
            seen.add(key)
            if kind == 'path' and len(value) < 6:
                continue
            entries.append(
                f'## I-{kind}-{len(entries)+1}\n'
                f'- Source: {source}\n'
                f'- Value: {value}\n'
                f'- Type: {kind}\n'
            )
    return entries


def extract_memory_updates(logs: List[Tuple[Path, str]]) -> Dict:
    contract = copy.deepcopy(load_contract())
    contract['meta']['generated_at'] = dt.datetime.now().isoformat()
    contract['meta']['source_files'] = [str(path) for path, _ in logs]
    contract['summary'] = {'loops_detected': 0, 'promotions': 0, 'index_items': 0, 'trace_loops_detected': 0}

    proc_counter_local = 0
    proc_counter_shared = 0

    for path, content in logs:
        lines = [line for line in content.splitlines() if line.strip()]
        promotable_lines = [line for line in lines if looks_promotable(line)]
        contract['summary']['loops_detected'] += len([l for l in promotable_lines if '已完成' in l or '闭环' in l])

        for line in promotable_lines:
            scope = 'shared' if looks_shared(line) else 'local'
            if scope == 'shared':
                proc_counter_shared += 1
                entry = to_procedural_entry('P-SHARED', path.name, line, proc_counter_shared)
                contract['shared']['procedural'].append(entry)
            else:
                proc_counter_local += 1
                entry = to_procedural_entry('P-LOCAL', path.name, line, proc_counter_local)
                contract['local']['procedural'].append(entry)
            contract['summary']['promotions'] += 1

        idx_entries = extract_index_entries(content, path.name)
        contract['local']['index'].extend(idx_entries)
        contract['summary']['index_items'] += len(idx_entries)

        for line in lines:
            if not looks_promotable(line) and not re.search(r'https?://|ou_|oc_|omt_|evt_|/', line):
                if len(contract['discarded']) < 20:
                    contract['discarded'].append({'source': path.name, 'reason': 'low_signal', 'content': line[:160]})

    return _dedupe_contract(contract)


def extract_trace_updates(traces: List[Tuple[Path, Dict]]) -> Dict:
    contract = copy.deepcopy(load_contract())
    contract['meta']['generated_at'] = dt.datetime.now().isoformat()
    contract['meta']['trace_files'] = [str(path) for path, _ in traces]
    contract['summary'] = {'loops_detected': 0, 'promotions': 0, 'index_items': 0, 'trace_loops_detected': 0}

    proc_counter = 0
    for path, trace in traces:
        task = trace.get('task', path.stem)
        checkpoints = trace.get('checkpoints') or []
        if checkpoints and trace.get('verify') and trace.get('writeback_layers'):
            contract['summary']['trace_loops_detected'] += 1
        for cp in checkpoints:
            proc_counter += 1
            line = f'{task} | DEC={cp.get("DEC", "")} | FACT={cp.get("FACT", "")} | NEXT={cp.get("NEXT", "")}'
            contract['local']['procedural'].append(
                f'## P-LOCAL-TRACE-{dt.datetime.now().strftime("%Y-%m-%d")}-{proc_counter:02d} {task[:40]}\n'
                f'- Trigger: extracted from trace {path.name}\n'
                f'- Goal: preserve verified task-flow pattern\n'
                f'- Evidence: {line}\n'
                f'- Recipe:\n'
                f'  1. Reuse this checkpoint flow for similar tasks.\n'
                f'  2. Verify before closeout.\n'
            )
            contract['summary']['promotions'] += 1

        verify = trace.get('verify') or {}
        if verify.get('evidence'):
            contract['local']['index'].append(
                f'## I-trace-verify-{len(contract["local"]["index"]) + 1}\n'
                f'- Source: {path.name}\n'
                f'- Value: {verify.get("evidence")}\n'
                f'- Type: {verify.get("evidence_type", "unknown")}\n'
            )
            contract['summary']['index_items'] += 1

        contract['local']['index'].append(
            f'## I-trace-file-{len(contract["local"]["index"]) + 1}\n'
            f'- Source: {path.name}\n'
            f'- Value: {path}\n'
            f'- Type: trace_path\n'
        )
        contract['summary']['index_items'] += 1

    return _dedupe_contract(contract)


def merge_contracts(*contracts: Dict) -> Dict:
    merged = copy.deepcopy(load_contract())
    merged['meta']['generated_at'] = dt.datetime.now().isoformat()
    merged['meta']['source_files'] = []
    merged['meta']['trace_files'] = []
    merged['summary'] = {'loops_detected': 0, 'promotions': 0, 'index_items': 0, 'trace_loops_detected': 0}
    merged['discarded'] = []

    for contract in contracts:
        if not contract:
            continue
        merged['meta']['source_files'].extend(contract.get('meta', {}).get('source_files', []))
        merged['meta']['trace_files'].extend(contract.get('meta', {}).get('trace_files', []))
        for scope in ('shared', 'local'):
            for key in ('procedural', 'index'):
                merged[scope][key].extend(contract.get(scope, {}).get(key, []))
        for key in merged['summary']:
            merged['summary'][key] += int(contract.get('summary', {}).get(key, 0) or 0)
        merged['discarded'].extend(contract.get('discarded', []))

    return _dedupe_contract(merged)


def _dedupe_contract(contract: Dict) -> Dict:
    for scope in ('shared', 'local'):
        for key in ('procedural', 'index'):
            seen = set()
            deduped = []
            for item in contract[scope][key]:
                if item in seen:
                    continue
                seen.add(item)
                deduped.append(item)
            contract[scope][key] = deduped
    return contract


def append_unique(path: Path, blocks: List[str], header: str):
    if not blocks:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding='utf-8', errors='ignore') if path.exists() else ''
    appended = 0
    parts = []
    for block in blocks:
        if block.strip() and block.strip() not in existing:
            parts.append(block.rstrip() + '\n')
            appended += 1
    if parts:
        with path.open('a', encoding='utf-8') as f:
            if not existing and header:
                f.write(header.rstrip() + '\n\n')
            f.write('\n'.join(parts))
    return appended


def apply_local_updates(workspace: Path, data: Dict) -> Dict:
    proc_path = workspace / 'memory-system' / 'Procedural.md'
    idx_path = workspace / 'memory-system' / 'Index.md'
    proc_added = append_unique(proc_path, data['local']['procedural'], '# Local Procedural Memory')
    idx_added = append_unique(idx_path, data['local']['index'], '# Local Index Memory')
    return {'procedural_added': proc_added, 'index_added': idx_added}


def main():
    parser = argparse.ArgumentParser(description='Auto-Dream v2 with constrained output contract')
    parser.add_argument('--workspace', default=None)
    parser.add_argument('--days', type=int, default=2)
    parser.add_argument('--trace-limit', type=int, default=10)
    parser.add_argument('--json-out', default=None)
    parser.add_argument('--stdout-json', action='store_true')
    parser.add_argument('--apply-local', action='store_true')
    args = parser.parse_args()

    workspace = resolve_workspace(args.workspace)
    logs = get_recent_logs(workspace, args.days)
    traces = get_recent_trace_files(workspace, args.trace_limit)

    log_data = extract_memory_updates(logs) if logs else None
    trace_data = extract_trace_updates(traces) if traces else None

    if not log_data and not trace_data:
        data = load_contract()
        data['meta']['generated_at'] = dt.datetime.now().isoformat()
        data['meta']['source_files'] = []
        data['meta']['trace_files'] = []
        data['summary'] = {'loops_detected': 0, 'promotions': 0, 'index_items': 0, 'trace_loops_detected': 0}
    else:
        data = merge_contracts(log_data, trace_data)

    if args.apply_local:
        data['apply_result'] = apply_local_updates(workspace, data)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

    if args.stdout_json or not args.json_out:
        print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

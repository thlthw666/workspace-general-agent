#!/usr/bin/env python3
"""skill_hub_lib

职责：
- 负责 Skill Hub manifest 解析、目标解析、sync 计划生成与审计
- 作为 resolve / sync / audit CLI 的共享逻辑层
- 默认以 `/root/.openclaw/skills` 为全局 source，以各 agent `workspace/skills` 为分发目标
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

import yaml  # type: ignore

DEFAULT_MANIFEST = Path('/root/.openclaw/shared-memory/skill-hub/manifest.yaml')
DEFAULT_SOURCE_DIR = Path('/root/.openclaw/skills')
DEFAULT_TARGETS_ROOT = Path('/root/.openclaw/agents')


def load_manifest(path: str | Path = DEFAULT_MANIFEST) -> dict[str, Any]:
    manifest_path = Path(path)
    data = yaml.safe_load(manifest_path.read_text(encoding='utf-8')) or {}
    if not isinstance(data, dict):
        raise ValueError(f'invalid manifest: {manifest_path}')
    data.setdefault('version', 1)
    data.setdefault('agents', {})
    data.setdefault('global_defaults', {})
    data['global_defaults'].setdefault('include', [])
    data['global_defaults'].setdefault('exclude', [])
    data.setdefault('private_skills', [])
    data.setdefault('sync_mode', {})
    data['sync_mode'].setdefault('default', 'symlink')
    data['sync_mode'].setdefault('overrides', {})
    return data


def list_source_skills(source_dir: str | Path = DEFAULT_SOURCE_DIR) -> list[str]:
    root = Path(source_dir)
    if not root.exists():
        return []
    return sorted([p.name for p in root.iterdir() if p.is_dir()])


def resolve_agent_skills(manifest: dict[str, Any], agent: str) -> dict[str, Any]:
    defaults = manifest.get('global_defaults', {})
    agent_cfg = (manifest.get('agents', {}) or {}).get(agent, {}) or {}
    private = set(manifest.get('private_skills', []) or [])
    desired: list[str] = []

    for name in defaults.get('include', []) or []:
        if name not in desired and name not in private:
            desired.append(name)
    for name in agent_cfg.get('include', []) or []:
        if name not in desired and name not in private:
            desired.append(name)

    excluded = set(defaults.get('exclude', []) or []) | set(agent_cfg.get('exclude', []) or []) | private
    desired = [name for name in desired if name not in excluded]

    default_mode = (manifest.get('sync_mode', {}) or {}).get('default', 'symlink')
    overrides = (manifest.get('sync_mode', {}) or {}).get('overrides', {}) or {}
    sync_modes = {name: overrides.get(name, default_mode) for name in desired}

    return {
        'agent': agent,
        'skills': sorted(desired),
        'excluded': sorted(excluded),
        'sync_modes': sync_modes,
    }


def resolve_target_dir(targets_root: str | Path, agent: str) -> Path:
    root = Path(targets_root)
    candidates = [
        root / agent / 'skills',
        root / agent / 'workspace' / 'skills',
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[-1]


def inspect_target(target_dir: str | Path) -> dict[str, dict[str, Any]]:
    target = Path(target_dir)
    items: dict[str, dict[str, Any]] = {}
    if not target.exists():
        return items
    for entry in sorted(target.iterdir()):
        if not (entry.is_dir() or entry.is_symlink()):
            continue
        record = {
            'path': str(entry),
            'is_symlink': entry.is_symlink(),
            'exists': entry.exists(),
            'broken': entry.is_symlink() and not entry.exists(),
        }
        if entry.is_symlink():
            try:
                record['target'] = str(entry.resolve())
            except Exception:
                record['target'] = ''
        items[entry.name] = record
    return items


def plan_sync(source_dir: str | Path, target_dir: str | Path, resolved: dict[str, Any]) -> dict[str, Any]:
    source = Path(source_dir)
    target = Path(target_dir)
    current = inspect_target(target)
    actions: list[dict[str, Any]] = []
    errors: list[str] = []

    for skill in resolved['skills']:
        src = source / skill
        mode = resolved['sync_modes'][skill]
        if not src.exists():
            errors.append(f'missing source skill: {skill}')
            continue
        existing = current.get(skill)
        desired_target = str(src.resolve())
        if mode == 'symlink':
            if existing and existing['is_symlink'] and not existing['broken'] and existing.get('target') == desired_target:
                continue
            actions.append({'action': 'symlink', 'skill': skill, 'source': str(src), 'target': str(target / skill), 'replace': bool(existing)})
        elif mode == 'copy':
            if existing and not existing['is_symlink'] and (Path(existing['path']) / 'SKILL.md').exists():
                continue
            actions.append({'action': 'copy', 'skill': skill, 'source': str(src), 'target': str(target / skill), 'replace': bool(existing)})
        else:
            errors.append(f'unsupported sync mode for {skill}: {mode}')

    desired_set = set(resolved['skills'])
    for skill, meta in current.items():
        if skill not in desired_set:
            actions.append({'action': 'remove', 'skill': skill, 'target': meta['path']})

    return {
        'ok': not errors,
        'agent': resolved['agent'],
        'target_dir': str(target),
        'actions': actions,
        'errors': errors,
    }


def execute_plan(plan: dict[str, Any]) -> dict[str, Any]:
    target_dir = Path(plan['target_dir'])
    target_dir.mkdir(parents=True, exist_ok=True)
    executed: list[dict[str, Any]] = []

    for item in plan['actions']:
        target = Path(item['target'])
        if item['action'] == 'remove':
            if target.is_symlink() or target.is_file():
                target.unlink(missing_ok=True)
            elif target.exists():
                shutil.rmtree(target)
            executed.append(item)
            continue

        if target.exists() or target.is_symlink():
            if target.is_symlink() or target.is_file():
                target.unlink(missing_ok=True)
            else:
                shutil.rmtree(target)

        if item['action'] == 'symlink':
            os.symlink(item['source'], item['target'])
        elif item['action'] == 'copy':
            shutil.copytree(item['source'], item['target'], symlinks=True)
        else:
            raise ValueError(f"unsupported action: {item['action']}")
        executed.append(item)

    return {
        'ok': True,
        'agent': plan['agent'],
        'target_dir': plan['target_dir'],
        'executed_count': len(executed),
        'executed': executed,
    }


def audit_target(source_dir: str | Path, target_dir: str | Path, resolved: dict[str, Any]) -> dict[str, Any]:
    source = Path(source_dir)
    target = Path(target_dir)
    current = inspect_target(target)
    missing: list[str] = []
    extra: list[str] = []
    broken: list[str] = []
    drift: list[str] = []

    for skill in resolved['skills']:
        src = source / skill
        mode = resolved['sync_modes'][skill]
        existing = current.get(skill)
        if not existing:
            missing.append(skill)
            continue
        if existing['broken']:
            broken.append(skill)
            continue
        if mode == 'symlink':
            if not existing['is_symlink'] or existing.get('target') != str(src.resolve()):
                drift.append(skill)
        elif mode == 'copy':
            if existing['is_symlink'] or not (Path(existing['path']) / 'SKILL.md').exists():
                drift.append(skill)

    desired_set = set(resolved['skills'])
    for skill, meta in current.items():
        if skill not in desired_set:
            extra.append(skill)
        if meta['broken'] and skill not in broken:
            broken.append(skill)

    summary = {
        'missing': len(missing),
        'extra': len(extra),
        'broken': len(broken),
        'drift': len(drift),
    }
    status = 'PASS' if sum(summary.values()) == 0 else 'WARN'
    return {
        'status': status,
        'agent': resolved['agent'],
        'target_dir': str(target),
        'summary': summary,
        'missing': missing,
        'extra': extra,
        'broken': broken,
        'drift': drift,
    }


def summarize_audit_reports(reports: list[dict[str, Any]]) -> str:
    total_agents = len(reports)
    totals = {
        'missing': 0,
        'extra': 0,
        'broken': 0,
        'drift': 0,
    }
    warn_agents: list[str] = []

    for report in reports:
        summary = report.get('summary', {}) or {}
        for key in totals:
            totals[key] += int(summary.get(key, 0) or 0)
        if report.get('status') != 'PASS':
            warn_agents.append(
                f"- {report.get('agent', 'unknown')}: "
                f"missing={summary.get('missing', 0)} "
                f"extra={summary.get('extra', 0)} "
                f"broken={summary.get('broken', 0)} "
                f"drift={summary.get('drift', 0)}"
            )

    overall = 'PASS' if not warn_agents else 'WARN'
    lines = [
        (
            f"Skill Hub audit: {overall} | agents={total_agents} | "
            f"missing={totals['missing']} extra={totals['extra']} "
            f"broken={totals['broken']} drift={totals['drift']}"
        )
    ]
    if warn_agents:
        lines.append('Non-pass agents:')
        lines.extend(warn_agents)
    return '\n'.join(lines) + '\n'



def json_dump(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + '\n'

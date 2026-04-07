#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from skill_hub_lib import (
    DEFAULT_MANIFEST,
    DEFAULT_SOURCE_DIR,
    DEFAULT_TARGETS_ROOT,
    audit_target,
    execute_plan,
    json_dump,
    load_manifest,
    plan_sync,
    resolve_agent_skills,
    resolve_target_dir,
)


def main() -> int:
    parser = argparse.ArgumentParser(description='Sync OpenClaw skills from global source to agent targets.')
    parser.add_argument('--manifest', default=str(DEFAULT_MANIFEST))
    parser.add_argument('--source-dir', default=str(DEFAULT_SOURCE_DIR))
    parser.add_argument('--targets-root', default=str(DEFAULT_TARGETS_ROOT))
    parser.add_argument('--agent', action='append', default=[])
    parser.add_argument('--all', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()

    manifest = load_manifest(Path(args.manifest))
    if args.all:
        agents = sorted((manifest.get('agents', {}) or {}).keys())
    else:
        agents = args.agent
    if not agents:
        raise SystemExit('must pass --agent <name> or --all')

    results = []
    exit_code = 0
    for agent in agents:
        resolved = resolve_agent_skills(manifest, agent)
        target_dir = resolve_target_dir(args.targets_root, agent)
        plan = plan_sync(args.source_dir, target_dir, resolved)
        payload = {
            'agent': agent,
            'dry_run': bool(args.dry_run),
            'resolved': resolved,
            **plan,
            'audit_before': audit_target(args.source_dir, target_dir, resolved),
        }
        if plan['errors']:
            exit_code = 1
        elif not args.dry_run:
            payload['apply'] = execute_plan(plan)
            payload['audit_after'] = audit_target(args.source_dir, target_dir, resolved)
        results.append(payload)

    out = results[0] if len(results) == 1 else {'results': results}
    print(json_dump(out), end='')
    return exit_code


if __name__ == '__main__':
    raise SystemExit(main())

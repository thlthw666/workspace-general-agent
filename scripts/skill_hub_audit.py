#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from skill_hub_lib import (
    DEFAULT_MANIFEST,
    DEFAULT_SOURCE_DIR,
    DEFAULT_TARGETS_ROOT,
    audit_target,
    json_dump,
    load_manifest,
    resolve_agent_skills,
    resolve_target_dir,
    summarize_audit_reports,
)


def main() -> int:
    parser = argparse.ArgumentParser(description='Audit actual agent skill dirs against Skill Hub manifest.')
    parser.add_argument('--manifest', default=str(DEFAULT_MANIFEST))
    parser.add_argument('--source-dir', default=str(DEFAULT_SOURCE_DIR))
    parser.add_argument('--targets-root', default=str(DEFAULT_TARGETS_ROOT))
    parser.add_argument('--agent', action='append', default=[])
    parser.add_argument('--all', action='store_true')
    parser.add_argument('--summary-text', action='store_true')
    args = parser.parse_args()

    manifest = load_manifest(Path(args.manifest))
    if args.all:
        agents = sorted((manifest.get('agents', {}) or {}).keys())
    else:
        agents = args.agent
    if not agents:
        raise SystemExit('must pass --agent <name> or --all')

    reports = []
    exit_code = 0
    for agent in agents:
        resolved = resolve_agent_skills(manifest, agent)
        target_dir = resolve_target_dir(args.targets_root, agent)
        report = audit_target(args.source_dir, target_dir, resolved)
        reports.append(report)
        if report['status'] != 'PASS':
            exit_code = 1

    if args.summary_text:
        print(summarize_audit_reports(reports), end='')
    else:
        out = reports[0] if len(reports) == 1 else {'reports': reports}
        print(json_dump(out), end='')
    return exit_code


if __name__ == '__main__':
    raise SystemExit(main())

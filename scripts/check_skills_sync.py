#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ALLOWED_NESTED_SKILL_CONTAINERS = {
    'planning-with-files-repo',
    'superpowers',
}


def normalize_name(name: str) -> str:
    return re.sub(r'[-_.\s]+', '', name.strip().lower())


def scan_skill_dirs(skills_dir: Path) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    norm_map: dict[str, list[str]] = {}

    if not skills_dir.exists():
        return {
            'skills_dir': str(skills_dir),
            'exists': False,
            'summary': {'total': 0, 'pass': 0, 'warn': 0, 'fail': 1},
            'skills': [],
            'issues': [{'level': 'fail', 'message': f'skills dir not found: {skills_dir}'}],
        }

    dirs = sorted([p for p in skills_dir.iterdir() if p.is_dir()])
    for skill_dir in dirs:
        name = skill_dir.name
        norm = normalize_name(name)
        norm_map.setdefault(norm, []).append(name)

        root_skill = skill_dir / 'SKILL.md'
        nested_skills = sorted(
            [p for p in skill_dir.rglob('SKILL.md') if p != root_skill]
        )
        issues: list[dict[str, str]] = []
        status = 'PASS'

        if not root_skill.exists():
            status = 'FAIL'
            issues.append({'level': 'fail', 'message': 'missing root SKILL.md'})
        if nested_skills and name not in ALLOWED_NESTED_SKILL_CONTAINERS:
            if status != 'FAIL':
                status = 'WARN'
            issues.append({
                'level': 'warn',
                'message': f'nested SKILL.md count={len(nested_skills)}',
            })
        if skill_dir.is_symlink():
            target = skill_dir.resolve()
            target_skill = target / 'SKILL.md'
            if not target.exists() or not target_skill.exists():
                if status == 'PASS':
                    status = 'WARN'
                issues.append({'level': 'warn', 'message': 'skill dir is broken symlink or target missing SKILL.md'})

        results.append({
            'name': name,
            'path': str(skill_dir),
            'normalized': norm,
            'root_skill_md': str(root_skill),
            'has_root_skill_md': root_skill.exists(),
            'nested_skill_count': len(nested_skills),
            'nested_skill_paths': [str(p.relative_to(skill_dir)) for p in nested_skills[:20]],
            'is_symlink': skill_dir.is_symlink(),
            'status': status,
            'issues': issues,
        })

    duplicate_norms = {k: v for k, v in norm_map.items() if len(v) > 1}
    if duplicate_norms:
        for row in results:
            if row['normalized'] in duplicate_norms:
                if row['status'] == 'PASS':
                    row['status'] = 'WARN'
                row['issues'].append({
                    'level': 'warn',
                    'message': 'normalized-name conflict: ' + ', '.join(sorted(duplicate_norms[row['normalized']])),
                })

    summary = {
        'total': len(results),
        'pass': sum(1 for r in results if r['status'] == 'PASS'),
        'warn': sum(1 for r in results if r['status'] == 'WARN'),
        'fail': sum(1 for r in results if r['status'] == 'FAIL'),
    }

    global_issues = []
    for norm, names in sorted(duplicate_norms.items()):
        global_issues.append({
            'level': 'warn',
            'message': f'normalized-name conflict ({norm}): ' + ', '.join(sorted(names)),
        })

    return {
        'skills_dir': str(skills_dir),
        'exists': True,
        'summary': summary,
        'skills': results,
        'issues': global_issues,
    }


def print_plain(report: dict[str, Any]) -> None:
    if not report['exists']:
        print(f"FAIL skills dir not found: {report['skills_dir']}")
        return

    summary = report['summary']
    print(f"Skills dir: {report['skills_dir']}")
    print(
        f"Summary: total={summary['total']} pass={summary['pass']} warn={summary['warn']} fail={summary['fail']}"
    )
    if report['issues']:
        print('\nGlobal issues:')
        for issue in report['issues']:
            print(f"- {issue['level'].upper()}: {issue['message']}")

    bad = [r for r in report['skills'] if r['status'] != 'PASS']
    if bad:
        print('\nNon-pass skills:')
        for row in bad:
            print(f"- {row['status']}: {row['name']}")
            for issue in row['issues']:
                print(f"    - {issue['level'].upper()}: {issue['message']}")
    else:
        print('\nAll skills passed sync checks.')


def main() -> int:
    parser = argparse.ArgumentParser(description='Check OpenClaw skills sync / directory structure.')
    parser.add_argument('--skills-dir', default='/root/.openclaw/skills')
    parser.add_argument('--json', action='store_true', help='print JSON report')
    parser.add_argument('--json-out', help='write JSON report to file')
    parser.add_argument('--strict', action='store_true', help='exit non-zero if any FAIL exists')
    args = parser.parse_args()

    report = scan_skill_dirs(Path(args.skills_dir))

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_plain(report)

    return 1 if args.strict and report['summary']['fail'] > 0 else 0


if __name__ == '__main__':
    raise SystemExit(main())

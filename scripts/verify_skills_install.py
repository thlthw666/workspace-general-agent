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

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


LINK_RE = re.compile(r'!?\[[^\]]*\]\(([^)]+)\)')
HEADING_RE = re.compile(r'^#\s+(.+?)\s*$')


def normalize_name(name: str) -> str:
    return re.sub(r'[-_.\s]+', '', name.strip().lower())


class SkillVerifier:
    def __init__(self, skills_dir: Path):
        self.skills_dir = skills_dir
        self.norm_map: dict[str, list[str]] = {}

    def parse_frontmatter(self, text: str) -> tuple[dict[str, Any], str]:
        if not text.startswith('---\n'):
            return {}, text
        parts = text.split('\n---\n', 1)
        if len(parts) != 2:
            return {}, text
        raw_yaml, body = parts[0][4:], parts[1]
        if yaml is not None:
            try:
                data = yaml.safe_load(raw_yaml) or {}
                if isinstance(data, dict):
                    return data, body
            except Exception:
                pass
        data: dict[str, Any] = {}
        for line in raw_yaml.splitlines():
            if ':' in line and not line.lstrip().startswith('-'):
                k, v = line.split(':', 1)
                data[k.strip()] = v.strip().strip('"\'')
        return data, body

    def extract_title(self, body: str) -> str | None:
        for line in body.splitlines():
            m = HEADING_RE.match(line.strip())
            if m:
                return m.group(1).strip()
        return None

    def extract_description(self, frontmatter: dict[str, Any], body: str) -> str | None:
        desc = frontmatter.get('description') if isinstance(frontmatter, dict) else None
        if isinstance(desc, str) and desc.strip():
            return desc.strip()
        lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
        for ln in lines[:8]:
            if ln.startswith('#'):
                continue
            if len(ln) >= 20:
                return ln
        return None

    def check_links(self, skill_dir: Path, body: str) -> list[str]:
        bad: list[str] = []
        for raw in LINK_RE.findall(body):
            link = raw.strip()
            if not link or link.startswith(('http://', 'https://', 'mailto:', '#', 'data:')):
                continue
            link = link.split('#', 1)[0].strip()
            if not link:
                continue
            target = Path(link).expanduser()
            if not target.is_absolute():
                target = (skill_dir / target).resolve()
            if not target.exists():
                bad.append(raw)
        return bad

    def verify_one(self, skill_dir: Path) -> dict[str, Any]:
        name = skill_dir.name
        norm = normalize_name(name)
        self.norm_map.setdefault(norm, []).append(name)
        root_skill = skill_dir / 'SKILL.md'
        nested_skills = sorted([p for p in skill_dir.rglob('SKILL.md') if p != root_skill])
        issues: list[dict[str, str]] = []
        status = 'PASS'

        if not root_skill.exists():
            status = 'FAIL'
            issues.append({'level': 'fail', 'message': 'missing root SKILL.md'})
            return {
                'name': name,
                'path': str(skill_dir),
                'status': status,
                'issues': issues,
                'title': None,
                'description': None,
                'has_frontmatter': False,
                'bad_links': [],
            }

        text = root_skill.read_text(encoding='utf-8', errors='replace')
        if not text.strip():
            status = 'FAIL'
            issues.append({'level': 'fail', 'message': 'SKILL.md is empty'})

        frontmatter, body = self.parse_frontmatter(text)
        has_frontmatter = bool(frontmatter)
        title = self.extract_title(body)
        desc = self.extract_description(frontmatter, body)
        bad_links = self.check_links(skill_dir, body)

        if not has_frontmatter:
            if status == 'PASS':
                status = 'WARN'
            issues.append({'level': 'warn', 'message': 'missing or unparsed frontmatter'})
        if not title:
            status = 'FAIL'
            issues.append({'level': 'fail', 'message': 'missing markdown title heading'})
        if not desc:
            if status == 'PASS':
                status = 'WARN'
            issues.append({'level': 'warn', 'message': 'missing description'})
        if nested_skills and name not in ALLOWED_NESTED_SKILL_CONTAINERS:
            if status == 'PASS':
                status = 'WARN'
            issues.append({'level': 'warn', 'message': f'nested SKILL.md count={len(nested_skills)}'})
        if bad_links:
            if status == 'PASS':
                status = 'WARN'
            issues.append({'level': 'warn', 'message': 'broken relative links: ' + ', '.join(bad_links[:5])})
        if skill_dir.is_symlink():
            target = skill_dir.resolve()
            target_skill = target / 'SKILL.md'
            if not target.exists() or not target_skill.exists():
                if status == 'PASS':
                    status = 'WARN'
                issues.append({'level': 'warn', 'message': 'skill dir is broken symlink or target missing SKILL.md'})

        return {
            'name': name,
            'path': str(skill_dir),
            'status': status,
            'issues': issues,
            'title': title,
            'description': desc,
            'has_frontmatter': has_frontmatter,
            'bad_links': bad_links,
        }

    def run(self) -> dict[str, Any]:
        if not self.skills_dir.exists():
            return {
                'skills_dir': str(self.skills_dir),
                'exists': False,
                'summary': {'total': 0, 'pass': 0, 'warn': 0, 'fail': 1},
                'skills': [],
                'issues': [{'level': 'fail', 'message': f'skills dir not found: {self.skills_dir}'}],
            }

        results = [self.verify_one(p) for p in sorted(self.skills_dir.iterdir()) if p.is_dir()]
        duplicate_norms = {k: v for k, v in self.norm_map.items() if len(v) > 1}
        if duplicate_norms:
            for row in results:
                names = duplicate_norms.get(normalize_name(row['name']))
                if names:
                    if row['status'] == 'PASS':
                        row['status'] = 'WARN'
                    row['issues'].append({'level': 'warn', 'message': 'normalized-name conflict: ' + ', '.join(sorted(names))})

        summary = {
            'total': len(results),
            'pass': sum(1 for r in results if r['status'] == 'PASS'),
            'warn': sum(1 for r in results if r['status'] == 'WARN'),
            'fail': sum(1 for r in results if r['status'] == 'FAIL'),
        }

        global_issues = [
            {'level': 'warn', 'message': f'normalized-name conflict ({k}): ' + ', '.join(sorted(v))}
            for k, v in sorted(duplicate_norms.items())
        ]

        return {
            'skills_dir': str(self.skills_dir),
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
    print(f"Summary: total={summary['total']} pass={summary['pass']} warn={summary['warn']} fail={summary['fail']}")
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
        print('\nAll skills passed verification.')


def main() -> int:
    parser = argparse.ArgumentParser(description='Verify installed OpenClaw skills.')
    parser.add_argument('--skills-dir', default='/root/.openclaw/skills')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--json-out')
    parser.add_argument('--strict', action='store_true', help='exit non-zero if FAIL exists')
    args = parser.parse_args()

    report = SkillVerifier(Path(args.skills_dir)).run()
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

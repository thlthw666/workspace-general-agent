import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WORKSPACE = Path('/root/.openclaw/workspace-general-agent')
SCRIPTS = WORKSPACE / 'scripts'
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import skill_hub_lib  # noqa: E402


class SkillHubTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / 'source'
        self.targets = self.root / 'agents'
        self.manifest = self.root / 'manifest.yaml'
        self.source.mkdir()
        self.targets.mkdir()
        for name in ['agent-evolution-ledger', 'wechat-reader', 'article-card-to-bitable', 'humanizer-zh', 'extra-skill']:
            skill_dir = self.source / name
            skill_dir.mkdir()
            (skill_dir / 'SKILL.md').write_text(f'# {name}\n', encoding='utf-8')
        agent_dir = self.targets / 'writer-agent' / 'skills'
        agent_dir.mkdir(parents=True)
        os.symlink(self.source / 'agent-evolution-ledger', agent_dir / 'agent-evolution-ledger')
        os.symlink(self.source / 'extra-skill', agent_dir / 'extra-skill')
        self.manifest.write_text(
            '\n'.join([
                'version: 1',
                'global_defaults:',
                '  include:',
                '    - agent-evolution-ledger',
                'agents:',
                '  writer-agent:',
                '    include:',
                '      - wechat-reader',
                '      - article-card-to-bitable',
                '    exclude:',
                '      - extra-skill',
                'private_skills:',
                '  - humanizer-zh',
                'sync_mode:',
                '  default: symlink',
                '  overrides:',
                '    article-card-to-bitable: copy',
                '',
            ]),
            encoding='utf-8',
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_resolve_agent_skills_merges_defaults_and_overrides(self):
        manifest = skill_hub_lib.load_manifest(self.manifest)
        resolved = skill_hub_lib.resolve_agent_skills(manifest, 'writer-agent')

        self.assertEqual(resolved['agent'], 'writer-agent')
        self.assertEqual(resolved['skills'], ['agent-evolution-ledger', 'article-card-to-bitable', 'wechat-reader'])
        self.assertEqual(resolved['sync_modes']['article-card-to-bitable'], 'copy')
        self.assertEqual(resolved['sync_modes']['wechat-reader'], 'symlink')
        self.assertNotIn('humanizer-zh', resolved['skills'])

    def test_plan_sync_reports_create_and_remove_actions(self):
        manifest = skill_hub_lib.load_manifest(self.manifest)
        resolved = skill_hub_lib.resolve_agent_skills(manifest, 'writer-agent')
        target_dir = self.targets / 'writer-agent' / 'skills'

        plan = skill_hub_lib.plan_sync(self.source, target_dir, resolved)

        actions = {(item['action'], item['skill']) for item in plan['actions']}
        self.assertIn(('copy', 'article-card-to-bitable'), actions)
        self.assertIn(('symlink', 'wechat-reader'), actions)
        self.assertIn(('remove', 'extra-skill'), actions)
        self.assertTrue(plan['ok'])

    def test_audit_target_reports_missing_extra_and_ok(self):
        manifest = skill_hub_lib.load_manifest(self.manifest)
        resolved = skill_hub_lib.resolve_agent_skills(manifest, 'writer-agent')
        target_dir = self.targets / 'writer-agent' / 'skills'

        report = skill_hub_lib.audit_target(self.source, target_dir, resolved)

        self.assertEqual(report['summary']['missing'], 2)
        self.assertEqual(report['summary']['extra'], 1)
        self.assertEqual(report['summary']['broken'], 0)
        self.assertEqual(report['status'], 'WARN')

    def test_sync_cli_dry_run_outputs_plan_json(self):
        cmd = [
            'python3', 'scripts/skill_hub_sync.py',
            '--manifest', str(self.manifest),
            '--source-dir', str(self.source),
            '--targets-root', str(self.targets),
            '--agent', 'writer-agent',
            '--dry-run',
            '--json',
        ]
        completed = subprocess.run(cmd, cwd=WORKSPACE, capture_output=True, text=True)

        self.assertEqual(completed.returncode, 0, msg=completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload['agent'], 'writer-agent')
        self.assertTrue(payload['dry_run'])
        self.assertTrue(any(item['action'] == 'remove' for item in payload['actions']))

    def test_summarize_audit_reports_outputs_pass_totals(self):
        reports = [
            {
                'status': 'PASS',
                'agent': 'writer-agent',
                'summary': {'missing': 0, 'extra': 0, 'broken': 0, 'drift': 0},
                'missing': [],
                'extra': [],
                'broken': [],
                'drift': [],
            },
            {
                'status': 'PASS',
                'agent': 'trend-agent',
                'summary': {'missing': 0, 'extra': 0, 'broken': 0, 'drift': 0},
                'missing': [],
                'extra': [],
                'broken': [],
                'drift': [],
            },
        ]

        text = skill_hub_lib.summarize_audit_reports(reports)

        self.assertIn('Skill Hub audit: PASS', text)
        self.assertIn('agents=2', text)
        self.assertIn('missing=0 extra=0 broken=0 drift=0', text)

    def test_audit_cli_summary_text_highlights_non_pass_agents(self):
        cmd = [
            'python3', 'scripts/skill_hub_audit.py',
            '--manifest', str(self.manifest),
            '--source-dir', str(self.source),
            '--targets-root', str(self.targets),
            '--agent', 'writer-agent',
            '--summary-text',
        ]
        completed = subprocess.run(cmd, cwd=WORKSPACE, capture_output=True, text=True)

        self.assertEqual(completed.returncode, 1)
        self.assertIn('Skill Hub audit: WARN', completed.stdout)
        self.assertIn('writer-agent', completed.stdout)
        self.assertIn('missing=2', completed.stdout)


if __name__ == '__main__':
    unittest.main()

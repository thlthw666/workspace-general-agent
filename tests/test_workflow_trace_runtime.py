import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import workflow_trace  # noqa: E402
import dream_v2  # noqa: E402


class WorkflowTraceRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.trace_dir = self.root / 'tasks' / 'workflow-traces'
        self.trace_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        self.tempdir.cleanup()

    def _write_trace(self, name: str, tool_calls: int, last_checkpoint_calls: int):
        trace = {
            'task': name,
            'goal': '测试 runtime 自动提醒',
            'success_criteria': ['提醒正确'],
            'failure_conditions': ['提醒错误'],
            'estimated_tool_calls': 9,
            'duration_min': 20,
            'task_type': 'long',
            'interaction_scope': 'internal',
            'risk_level': 'normal',
            'task_state': 'continuation',
            'intake': {'needs_checkpoint': True},
            'recall': {'KNOWN': [], 'RULES': [], 'ENTITIES': [], 'GAPS': []},
            'checkpoints': [
                {
                    'DEC': '已有 checkpoint',
                    'FACT': 'trace 已存在',
                    'RISK': '等待提醒',
                    'NEXT': '继续执行',
                    'tool_calls_at_checkpoint': last_checkpoint_calls,
                }
            ],
            'verify': {},
            'writeback_layers': [],
            'metrics': {'tool_calls': tool_calls, 'retry_count': 0, 'fallback_count': 0},
            'executed_nodes': ['intake', 'plan', 'recall', 'checkpoint']
        }
        path = self.trace_dir / f'{name}.json'
        path.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding='utf-8')
        return path

    def test_scan_checkpoint_reminders_returns_only_traces_that_need_attention(self):
        self._write_trace('needs-reminder', tool_calls=8, last_checkpoint_calls=4)
        self._write_trace('fresh-trace', tool_calls=5, last_checkpoint_calls=4)

        result = workflow_trace.scan_checkpoint_reminders(self.trace_dir, threshold=3)

        self.assertEqual(result['count'], 1)
        self.assertEqual(result['items'][0]['task'], 'needs-reminder')
        self.assertTrue(result['items'][0]['checkpoint_reminder']['should_remind'])

    def test_dream_v2_collects_trace_sources_and_extracts_trace_based_updates(self):
        trace_path = self._write_trace('trace-for-dream', tool_calls=8, last_checkpoint_calls=4)
        trace = json.loads(trace_path.read_text(encoding='utf-8'))
        trace['verify'] = {'evidence_type': 'path', 'evidence': '/tmp/final-report.md'}
        trace['writeback_layers'] = ['daily', 'procedural', 'index']
        trace_path.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding='utf-8')

        sources = dream_v2.get_recent_trace_files(self.root, limit=5)
        data = dream_v2.extract_trace_updates(sources)

        self.assertEqual(len(sources), 1)
        self.assertIn('trace-for-dream.json', data['meta']['trace_files'][0])
        self.assertTrue(any('P-LOCAL-TRACE' in item for item in data['local']['procedural']))
        self.assertTrue(any('/tmp/final-report.md' in item for item in data['local']['index']))

    def test_scan_checkpoint_reminders_skips_invalid_json_trace_files(self):
        self._write_trace('healthy-trace', tool_calls=8, last_checkpoint_calls=4)
        (self.trace_dir / 'broken.json').write_text('{not-valid-json', encoding='utf-8')

        result = workflow_trace.scan_checkpoint_reminders(self.trace_dir, threshold=3)

        self.assertEqual(result['count'], 1)
        self.assertEqual(result['skipped_count'], 1)
        self.assertEqual(result['items'][0]['task'], 'healthy-trace')

    def test_dream_v2_stdout_json_remains_stable_when_pipe_is_closed_early(self):
        repo_root = Path(__file__).resolve().parents[1]
        cmd = "python3 scripts/dream_v2.py --stdout-json | head -n 1 >/dev/null"

        completed = subprocess.run(
            ['bash', '-lc', cmd],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 0, msg=completed.stderr)
        self.assertNotIn('BrokenPipeError', completed.stderr)


if __name__ == '__main__':
    unittest.main()

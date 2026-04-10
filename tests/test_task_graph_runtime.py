import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import task_graph_runtime  # noqa: E402
import workflow_trace_store  # noqa: E402


class TaskGraphRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.graph_file = self.root / 'task-graph.json'
        self.trace_file = self.root / 'trace.json'
        workflow_trace_store.start_trace(
            task='runtime pressure test',
            goal='验证 task-graph 与 trace 打通',
            success=['task-graph 有结构化字段'],
            failure=['graph 未更新'],
            estimated_tool_calls=6,
            estimated_minutes=10,
            external=False,
            output=self.trace_file,
        )

    def tearDown(self):
        self.tempdir.cleanup()

    def test_sync_from_trace_creates_structured_task_entry(self):
        result = task_graph_runtime.sync_from_trace(
            self.graph_file,
            self.trace_file,
            task_id='runtime-pressure-test',
            owner='general-agent',
            priority='high',
        )
        task = result['task']
        self.assertEqual(task['task_id'], 'runtime-pressure-test')
        self.assertEqual(task['id'], 'runtime-pressure-test')
        self.assertEqual(task['status'], 'working')
        self.assertEqual(task['verify_status'], 'pending')
        self.assertEqual(task['delivery_status'], 'pending')
        self.assertEqual(task['trace_file'], str(self.trace_file))

    def test_sync_from_trace_marks_done_after_verify_and_writeback(self):
        workflow_trace_store.update_verify(self.trace_file, 'path', '/tmp/proof.txt')
        workflow_trace_store.update_writeback(self.trace_file, ['daily', 'procedural'])
        result = task_graph_runtime.sync_from_trace(
            self.graph_file,
            self.trace_file,
            task_id='runtime-pressure-test',
            owner='general-agent',
        )
        task = result['task']
        self.assertEqual(task['status'], 'done')
        self.assertEqual(task['verify_status'], 'passed')
        self.assertEqual(task['delivery_status'], 'delivered')
        self.assertEqual(task['last_evidence'], '/tmp/proof.txt')

    def test_normalize_graph_backfills_legacy_entries(self):
        legacy = {
            'version': '1.0',
            'active_tasks': [
                {
                    'id': 'legacy-task',
                    'title': 'legacy',
                    'owner': 'general-agent',
                    'phase': '执行中，下一步继续推进',
                    'priority': 'medium',
                    'last_updated': '2026-04-10 09:00 CST',
                    'context_hint': 'legacy'
                }
            ]
        }
        self.graph_file.write_text(json.dumps(legacy, ensure_ascii=False, indent=2), encoding='utf-8')
        normalized = task_graph_runtime.normalize_graph_file(self.graph_file)
        task = normalized['active_tasks'][0]
        self.assertEqual(task['task_id'], 'legacy-task')
        self.assertEqual(task['status'], 'working')
        self.assertIn('verify_status', task)
        self.assertIn('delivery_status', task)


if __name__ == '__main__':
    unittest.main()

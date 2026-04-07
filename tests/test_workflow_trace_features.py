import json
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import workflow_trace  # noqa: E402
import workflow_trace_core  # noqa: E402
import workflow_trace_store  # noqa: E402
import workflow_trace_validate  # noqa: E402


class WorkflowTraceFeatureTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.trace_file = self.root / 'trace.json'
        self.task_plan = self.root / 'task_plan.md'
        self.progress = self.root / 'progress.md'
        self.task_plan.write_text('# Task Plan\n\nInitial\n', encoding='utf-8')
        self.progress.write_text('# Progress\n\nStart\n', encoding='utf-8')

    def tearDown(self):
        self.tempdir.cleanup()

    def _seed_trace(self):
        trace = {
            'task': '继续推进记忆驱动工作流',
            'goal': '让 trace 和 planning 文件联动',
            'success_criteria': ['progress 能显示最新状态'],
            'failure_conditions': ['planning 文件没有更新'],
            'estimated_tool_calls': 8,
            'duration_min': 20,
            'task_type': 'long',
            'interaction_scope': 'internal',
            'risk_level': 'normal',
            'task_state': 'continuation',
            'intake': {'needs_checkpoint': True},
            'recall': {
                'KNOWN': ['规则层已落地'],
                'RULES': ['长任务必须走 recall/checkpoint/verify/writeback'],
                'ENTITIES': ['scripts/workflow_trace.py'],
                'GAPS': ['把 planning 联动起来']
            },
            'checkpoints': [
                {
                    'DEC': '新增 workflow_trace.py',
                    'FACT': 'trace 可以持久化',
                    'RISK': 'planning 还未联动',
                    'NEXT': '补 sync-plan',
                    'tool_calls_at_checkpoint': 4
                }
            ],
            'verify': {'evidence_type': 'path', 'evidence': '/tmp/trace.json'},
            'writeback_layers': ['daily', 'procedural'],
            'metrics': {'tool_calls': 4, 'retry_count': 0, 'fallback_count': 0},
            'executed_nodes': ['intake', 'plan', 'recall', 'checkpoint', 'verify', 'writeback']
        }
        self.trace_file.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding='utf-8')
        return trace

    def test_sync_plan_files_appends_trace_summary_to_progress_and_task_plan(self):
        self._seed_trace()
        result = workflow_trace.sync_plan_files(self.trace_file, self.task_plan, self.progress)

        task_plan_text = self.task_plan.read_text(encoding='utf-8')
        progress_text = self.progress.read_text(encoding='utf-8')

        self.assertTrue(result['updated_task_plan'])
        self.assertTrue(result['updated_progress'])
        self.assertIn('Workflow Trace', task_plan_text)
        self.assertIn(str(self.trace_file), task_plan_text)
        self.assertIn('最新 Checkpoint', progress_text)
        self.assertIn('NEXT: 补 sync-plan', progress_text)

    def test_should_trigger_checkpoint_reminder_when_tool_calls_since_last_checkpoint_reaches_threshold(self):
        self._seed_trace()
        trace = workflow_trace.read_trace(self.trace_file)
        trace['metrics']['tool_calls'] = 7
        self.trace_file.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding='utf-8')

        decision = workflow_trace.should_trigger_checkpoint_reminder(trace)

        self.assertTrue(decision['should_remind'])
        self.assertEqual(decision['reason'], 'tool_call_threshold_reached')
        self.assertGreaterEqual(decision['tool_calls_since_last_checkpoint'], 3)

    def test_should_not_trigger_checkpoint_reminder_when_recent_checkpoint_is_fresh(self):
        self._seed_trace()
        trace = workflow_trace.read_trace(self.trace_file)
        trace['metrics']['tool_calls'] = 5
        self.trace_file.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding='utf-8')

        decision = workflow_trace.should_trigger_checkpoint_reminder(trace)

        self.assertFalse(decision['should_remind'])
        self.assertEqual(decision['reason'], 'fresh_enough')

    def test_validate_trace_file_reports_schema_critical_when_required_types_are_wrong(self):
        trace = self._seed_trace()
        trace['success_criteria'] = 'not-a-list'
        trace['metrics'] = 'not-a-dict'
        self.trace_file.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding='utf-8')

        result = workflow_trace.validate_trace_file(self.trace_file)

        self.assertEqual(result['status'], 'FAIL')
        self.assertGreaterEqual(result['summary']['critical'], 2)
        self.assertTrue(any(issue['code'] == 'schema.type_mismatch' for issue in result['issues']))

    def test_validate_trace_file_grades_workflow_findings_into_error_and_warning(self):
        trace = self._seed_trace()
        trace['verify'] = {}
        trace['writeback_layers'] = ['procedural']
        self.trace_file.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding='utf-8')

        result = workflow_trace.validate_trace_file(self.trace_file)

        self.assertEqual(result['status'], 'FAIL')
        self.assertGreaterEqual(result['summary']['error'], 1)
        self.assertGreaterEqual(result['summary']['warning'], 1)
        self.assertTrue(any(issue['level'] == 'error' for issue in result['issues']))
        self.assertTrue(any(issue['level'] == 'warning' for issue in result['issues']))

    def test_workflow_trace_core_validate_trace_data_matches_file_validation(self):
        trace = self._seed_trace()

        file_result = workflow_trace.validate_trace_file(self.trace_file)
        core_result = workflow_trace_core.validate_trace_data(trace)

        self.assertEqual(core_result['status'], file_result['status'])
        self.assertEqual(core_result['summary'], file_result['summary'])
        self.assertEqual(core_result['schema_ok'], file_result['schema_ok'])

    def test_workflow_trace_store_roundtrip_start_and_checkpoint(self):
        output = self.root / 'store-trace.json'

        workflow_trace_store.start_trace(
            task='store roundtrip',
            goal='验证 store 层独立可用',
            success=['trace 落盘'],
            failure=['trace 未写入'],
            estimated_tool_calls=6,
            estimated_minutes=10,
            external=False,
            output=output,
        )
        workflow_trace_store.append_checkpoint(
            output,
            decision='写入 checkpoint',
            fact='store 可独立修改 trace',
            risk='如果没持久化会丢状态',
            next_step='继续下一步',
            tool_calls=2,
            retry_inc=0,
            fallback_inc=0,
        )

        trace = workflow_trace_store.read_trace(output)

        self.assertEqual(trace['task'], 'store roundtrip')
        self.assertEqual(trace['metrics']['tool_calls'], 2)
        self.assertEqual(trace['checkpoints'][0]['NEXT'], '继续下一步')
        self.assertIn('checkpoint', trace['executed_nodes'])

    def test_validate_trace_file_includes_trace_file_metadata_for_success_and_failure(self):
        trace = self._seed_trace()

        success_result = workflow_trace.validate_trace_file(self.trace_file)
        missing_result = workflow_trace_validate.validate_trace_file(self.root / 'missing.json', workflow_trace_store.read_trace)
        core_result = workflow_trace_core.validate_trace_file(self.trace_file)

        self.assertEqual(success_result['trace_file'], str(self.trace_file))
        self.assertEqual(core_result['trace_file'], str(self.trace_file))
        self.assertEqual(missing_result['trace_file'], str(self.root / 'missing.json'))
        self.assertIn(success_result['status'], {'PASS', 'WARN', 'FAIL'})

    def test_workflow_trace_modules_expose_boundary_docstrings(self):
        for module in (workflow_trace, workflow_trace_core, workflow_trace_store, workflow_trace_validate):
            self.assertIsNotNone(module.__doc__)
            self.assertIn('职责', module.__doc__)


if __name__ == '__main__':
    unittest.main()

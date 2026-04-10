import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import contract_validator  # noqa: E402
import hud  # noqa: E402
import workflow_trace_core  # noqa: E402
import workflow_trace_store  # noqa: E402


class ContractAndHudTests(unittest.TestCase):
    def test_validate_contract_requires_status_result_and_evidence(self):
        ok, msg = contract_validator.validate_contract({"status": "success", "result": "ok", "evidence": "/tmp/out.txt"})
        self.assertTrue(ok)
        self.assertEqual(msg, "Valid Contract")

        ok, msg = contract_validator.validate_contract({"status": "success", "result": "ok", "evidence": "x"})
        self.assertFalse(ok)
        self.assertIn("Evidence", msg)

    def test_hud_marks_old_non_terminal_tasks_as_orphaned(self):
        task = {"phase": "等待下一步人工决定", "last_updated": "2026-03-30"}
        self.assertTrue(hud.is_stale_task(task, now=hud.datetime(2026, 4, 10, 8, 0)))

    def test_hud_does_not_mark_done_task_as_orphaned(self):
        task = {"phase": "任务已收口，等待下次触发", "last_updated": "2026-03-30"}
        self.assertFalse(hud.is_stale_task(task, now=hud.datetime(2026, 4, 10, 8, 0)))

    def test_hud_does_not_treat_completed_one_round_as_terminal_task(self):
        task = {"phase": "2026-04-09 11:03 CST 已完成一轮待审复核，下一步继续收口", "last_updated": "2026-04-09 11:03 CST"}
        self.assertFalse(hud.is_terminal_phase(task["phase"]))

    def test_workflow_trace_accept_subagent_report_rejects_invalid_contract(self):
        with tempfile.TemporaryDirectory() as td:
            trace_file = Path(td) / "trace.json"
            workflow_trace_store.start_trace(
                task='subagent contract',
                goal='gate invalid report',
                success=['report validated'],
                failure=['invalid report accepted'],
                estimated_tool_calls=3,
                estimated_minutes=5,
                external=False,
                output=trace_file,
            )
            result = workflow_trace_core.accept_subagent_report(trace_file, {"status": "success", "result": "ok", "evidence": "x"})
            self.assertEqual(result["status"], "DENY")
            trace = workflow_trace_store.read_trace(trace_file)
            self.assertEqual(trace["verify"], {})

    def test_workflow_trace_accept_subagent_report_updates_verify_on_valid_contract(self):
        with tempfile.TemporaryDirectory() as td:
            trace_file = Path(td) / "trace.json"
            workflow_trace_store.start_trace(
                task='subagent contract',
                goal='accept valid report',
                success=['report validated'],
                failure=['valid report rejected'],
                estimated_tool_calls=3,
                estimated_minutes=5,
                external=False,
                output=trace_file,
            )
            report = {"status": "success", "result": "done", "evidence": "/tmp/proof.txt", "risks": "none"}
            result = workflow_trace_core.accept_subagent_report(trace_file, report)
            self.assertEqual(result["status"], "PASS")
            trace = workflow_trace_store.read_trace(trace_file)
            self.assertEqual(trace["verify"]["evidence_type"], "subagent_contract")
            payload = json.loads(trace["verify"]["evidence"])
            self.assertEqual(payload["status"], "success")
            self.assertEqual(payload["evidence"], "/tmp/proof.txt")


if __name__ == '__main__':
    unittest.main()

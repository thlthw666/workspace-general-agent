import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

import sys
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSPACE / 'scripts'))

import morning_task_summary as mts


class MorningTaskSummaryTests(unittest.TestCase):
    def setUp(self):
        self.jobs = [
            {
                'name': 'trend-heartbeat-hourly',
                'schedule': {'expr': '0,30 * * * *'},
                'state': {'lastStatus': 'ok'},
            },
            {
                'name': 'Skill Hub 自动巡检（06:30）',
                'schedule': {'expr': '30 6 * * *'},
                'state': {'lastStatus': 'error', 'lastError': 'cron: job execution timed out'},
            },
            {
                'name': '每日夜间汇总报告（21:20）-v4',
                'schedule': {'expr': '20 21 * * *'},
                'state': {'lastStatus': 'ok'},
            },
        ]

    def test_build_report_includes_key_sections_and_skill_hub(self):
        text = mts.build_report(
            jobs=self.jobs,
            now=datetime(2026, 4, 8, 7, 0, tzinfo=ZoneInfo('Asia/Shanghai')),
            skill_hub_summary='Skill Hub audit: WARN | agents=5 | missing=1 extra=0 broken=0 drift=0',
        )

        self.assertIn('石头哥，早。以下是今日晨报', text)
        self.assertIn('1) 昨日任务完成情况', text)
        self.assertIn('- trend-heartbeat-hourly：ok', text)
        self.assertIn('- 每日夜间汇总报告（21:20）-v4：ok', text)
        self.assertIn('2) 异常与待处理', text)
        self.assertIn('Skill Hub audit: WARN | agents=5 | missing=1 extra=0 broken=0 drift=0', text)
        self.assertIn('Skill Hub 自动巡检（06:30）', text)
        self.assertIn('3) 今天固定节奏', text)
        self.assertIn('- 07:00 汇总（当前）', text)

    def test_build_report_when_all_green_marks_no_blocker(self):
        jobs = [
            {
                'name': 'trend-heartbeat-hourly',
                'schedule': {'expr': '0,30 * * * *'},
                'state': {'lastStatus': 'ok'},
            },
            {
                'name': '每日夜间汇总报告（21:20）-v4',
                'schedule': {'expr': '20 21 * * *'},
                'state': {'lastStatus': 'ok'},
            },
        ]

        text = mts.build_report(
            jobs=jobs,
            now=datetime(2026, 4, 8, 7, 0, tzinfo=ZoneInfo('Asia/Shanghai')),
            skill_hub_summary='Skill Hub audit: PASS | agents=5 | missing=0 extra=0 broken=0 drift=0',
        )

        self.assertIn('无新的阻塞异常', text)
        self.assertIn('Skill Hub audit: PASS | agents=5 | missing=0 extra=0 broken=0 drift=0', text)


if __name__ == '__main__':
    unittest.main()

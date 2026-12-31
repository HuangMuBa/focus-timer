import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import focus_timer


class FakeClock:
    """可手动推进的假时钟，sleep 直接推进时间，不真等。"""

    def __init__(self):
        self.now = 0.0

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class FocusTimerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = os.path.join(self.tmp.name, "sessions.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_session_records_completed(self):
        fake = FakeClock()
        ticks = []
        record = focus_timer.run_session(
            90, label="写代码", log_path=self.log,
            sleep=fake.sleep, clock=fake.clock, tick=ticks.append)
        self.assertTrue(record["completed"])
        self.assertEqual(record["planned_seconds"], 90)
        self.assertAlmostEqual(record["actual_seconds"], 90)
        self.assertTrue(ticks)
        sessions = focus_timer.load_sessions(self.log)
        self.assertEqual(len(sessions), 1)
        self.assertEqual(sessions[0]["label"], "写代码")

    def test_interrupted_session_recorded_uncompleted(self):
        fake = FakeClock()

        def boom(seconds):
            fake.now += seconds
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            focus_timer.run_session(600, label="阅读", log_path=self.log,
                                    sleep=boom, clock=fake.clock)
        sessions = focus_timer.load_sessions(self.log)
        self.assertEqual(len(sessions), 1)
        self.assertFalse(sessions[0]["completed"])

    def test_summarize(self):
        focus_timer.record_session(self.log, "写代码", 1500, 1500, True)
        focus_timer.record_session(self.log, "写代码", 1500, 600, False)
        focus_timer.record_session(self.log, "阅读", 900, 900, True)
        summary = focus_timer.summarize(focus_timer.load_sessions(self.log))
        self.assertEqual(summary["sessions"], 3)
        self.assertEqual(summary["completed"], 2)
        self.assertEqual(summary["total_minutes"], 50.0)
        self.assertEqual(summary["by_label_minutes"]["写代码"], 35.0)
        self.assertEqual(summary["by_label_minutes"]["阅读"], 15.0)

    def test_cli_stats_json(self):
        focus_timer.record_session(self.log, "专注", 60, 60, True)
        out = io.StringIO()
        with redirect_stdout(out):
            rc = focus_timer.main(["stats", "--log", self.log, "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(out.getvalue())
        self.assertEqual(data["sessions"], 1)
        self.assertEqual(data["total_minutes"], 1.0)

    def test_load_missing_log(self):
        self.assertEqual(
            focus_timer.load_sessions(os.path.join(self.tmp.name, "nope")), [])


if __name__ == "__main__":
    unittest.main()

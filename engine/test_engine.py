# エンジンの動作確認。使い方: python3 engine/test_engine.py
import json, os, subprocess, sys, tempfile, unittest
from datetime import datetime, timedelta

ENGINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine.py")
T0 = datetime.fromisoformat("2026-12-12T21:00:00+09:00")


class Engine:
    def __init__(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "saves", "state-ch1.json")

    def run(self, hours, *args):
        env = dict(os.environ, ENGINE_NOW=(T0 + timedelta(hours=hours)).isoformat())
        r = subprocess.run([sys.executable, "-I", ENGINE, self.path, *args],
                           capture_output=True, text=True, env=env)
        return json.loads(r.stdout)

    def state(self):
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)


class TestEngine(unittest.TestCase):
    def setUp(self):
        self.e = Engine()
        self.assertEqual(self.e.run(0, "init", "テスト")["result"], "OK")

    def test_init_makes_save_folder(self):
        s = self.e.state()
        self.assertEqual(s["operator_name"], "テスト")
        self.assertEqual(self.e.run(0, "check")["result"], "OK")

    def test_init_twice_stops(self):
        self.assertEqual(self.e.run(0, "init", "x")["result"], "STOP")

    def test_rate_mission1(self):
        r = self.e.run(0, "rate", "1", "調査重視")
        self.assertEqual(r["rate"], 65)  # 基準70 / 不得手-10 / 指針が合っている+5

    def test_order_blocks_mission2_first(self):
        self.assertEqual(self.e.run(0, "depart", "2", "慎重")["result"], "BLOCKED")

    def test_full_report_cycle(self):
        d = self.e.run(0, "depart", "1", "調査重視", "--note", "記録帳を探す")
        self.assertEqual(d["result"], "OK")
        self.assertIn(d["grade"], ("大成功", "成功", "失敗", "大失敗"))
        self.assertEqual(self.e.run(1, "radio")["result"], "OK")
        self.assertEqual(self.e.run(2, "report", "begin")["result"], "NOT_YET")
        self.assertEqual(self.e.run(7, "report", "begin")["result"], "OK")
        a = self.e.run(7, "apply")
        self.assertEqual(a["result"], "OK")
        self.assertEqual(self.e.run(7, "apply")["result"], "ALREADY")
        self.assertEqual(self.e.run(7, "report", "posting")["result"], "OK")
        self.assertEqual(self.e.run(7, "report", "finish")["result"], "OK")
        s = self.e.state()
        self.assertIsNone(s["current_dispatch"])
        self.assertIn(s["missions"]["1"], ("success", "partial", "failed"))
        self.assertEqual(self.e.run(8, "after", "市民")["result"], "OK")
        self.assertEqual(self.e.run(8, "after", "市民")["result"], "BLOCKED")
        self.assertEqual(self.e.run(8, "minase", "伏せる")["result"], "OK")
        self.assertEqual(self.e.run(8, "check")["result"], "OK")

    def test_finish_before_apply_stops(self):
        self.e.run(0, "depart", "1", "調査重視")
        self.e.run(7, "report", "begin")
        self.assertEqual(self.e.run(7, "report", "finish")["result"], "STOP")

    def test_time_runs_out(self):
        self.assertEqual(self.e.run(91, "status")["result"], "ENDING_B")
        self.assertEqual(self.e.state()["ending"], "B")

    def test_off_duty_stops_clock(self):
        self.assertEqual(self.e.run(10, "offduty", "start")["result"], "OK")
        self.assertEqual(self.e.run(200, "offduty", "end")["result"], "OK")
        r = self.e.run(201, "status")
        self.assertEqual(r["hayate_stage"], 1)
        self.assertIsNone(r["ending"])

    def test_rest(self):
        self.assertEqual(self.e.run(0, "rest", "start")["result"], "OK")
        self.assertEqual(self.e.run(3, "rest", "end")["result"], "NOT_YET")
        self.assertEqual(self.e.run(6, "rest", "end")["result"], "OK")

    def test_broken_state_stops(self):
        s = self.e.state()
        s["missions"]["2"] = "success"
        with open(self.e.path, "w", encoding="utf-8") as f:
            json.dump(s, f)
        self.assertEqual(self.e.run(0, "check")["result"], "STOP")


if __name__ == "__main__":
    unittest.main()

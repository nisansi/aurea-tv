import json
import tempfile
import unittest
from pathlib import Path

from scripts.epg_health import record_source_check, restore_source_history, save_source_history


class EpgHealthTests(unittest.TestCase):
    def test_records_attempt_and_preserves_last_success_after_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            path = root / "dist" / "guide.json"
            path.write_text(json.dumps({"health": [{"name": "Open-EPG Spain", "ok": True}]}), encoding="utf-8")

            record_source_check(root, "Open-EPG Spain", True, now_ms=1000)
            record_source_check(root, "Open-EPG Spain", False, "timeout", now_ms=2000)

            health = json.loads(path.read_text(encoding="utf-8"))["health"][0]
            self.assertFalse(health["ok"])
            self.assertEqual(health["last_attempt_at"], 2000)
            self.assertEqual(health["last_checked_at"], 2000)
            self.assertEqual(health["last_success_at"], 1000)
            self.assertEqual(health["last_error"], "timeout")

    def test_persists_last_success_between_package_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            (root / "dist" / "guide.json").write_text(
                json.dumps({"health": [{"name": "Orange TV EPG", "ok": False,
                                        "last_attempt_at": 2000, "last_success_at": 1000}]}),
                encoding="utf-8",
            )
            history = root / ".cache" / "epg-health.json"
            save_source_history(root, history)

            next_run = root / "next"
            (next_run / "dist").mkdir(parents=True)
            (next_run / "dist" / "guide.json").write_text(
                json.dumps({"health": [{"name": "Orange TV EPG", "ok": True, "count": 8}]}),
                encoding="utf-8",
            )
            restored = restore_source_history(next_run, history)
            saved = json.loads((next_run / "dist" / "guide.json").read_text(encoding="utf-8"))
            entry = saved["health"][0]
            self.assertEqual(restored, 1)
            self.assertEqual(entry["last_success_at"], 1000)
            self.assertEqual(entry["last_attempt_at"], 2000)
            self.assertEqual(entry["count"], 8)
            self.assertTrue(entry["ok"])


if __name__ == "__main__":
    unittest.main()

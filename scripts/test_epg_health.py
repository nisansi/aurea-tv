import json
import tempfile
import unittest
from pathlib import Path

from scripts.epg_health import record_source_check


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


if __name__ == "__main__":
    unittest.main()

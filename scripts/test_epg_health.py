import io
import json
import tempfile
import urllib.error
import unittest
from pathlib import Path

from scripts.epg_health import record_source_check, read_response_limited, restore_source_history, save_source_history, urlopen_with_retry


class EpgHealthTests(unittest.TestCase):
    def test_multi_source_history_survives_multiple_restore_cycles_independently(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            guide_path = root / "dist" / "guide.json"
            history = root / "history.json"

            guide_path.write_text(json.dumps({"health": [
                {"name": "Source A", "ok": True},
                {"name": "Source B", "ok": True},
            ]}), encoding="utf-8")
            record_source_check(root, "Source A", True, now_ms=1000)
            record_source_check(root, "Source B", True, now_ms=1500)
            save_source_history(root, history)

            next_run = root / "next"
            (next_run / "dist").mkdir(parents=True)
            next_guide = next_run / "dist" / "guide.json"
            next_guide.write_text(json.dumps({"health": [
                {"name": "Source A", "ok": True, "channels": 12},
                {"name": "Source B", "ok": True, "channels": 8},
            ]}), encoding="utf-8")
            self.assertEqual(restore_source_history(next_run, history), 2)
            record_source_check(next_run, "Source A", False, "temporary timeout", now_ms=2000)
            record_source_check(next_run, "Source B", True, now_ms=2500)
            save_source_history(next_run, history)

            final_run = root / "final"
            (final_run / "dist").mkdir(parents=True)
            final_guide = final_run / "dist" / "guide.json"
            final_guide.write_text(json.dumps({"health": []}), encoding="utf-8")
            self.assertEqual(restore_source_history(final_run, history), 2)
            health = {entry["name"]: entry for entry in json.loads(
                final_guide.read_text(encoding="utf-8")
            )["health"]}

            self.assertEqual(health["Source A"]["last_success_at"], 1000)
            self.assertEqual(health["Source A"]["last_attempt_at"], 2000)
            self.assertEqual(health["Source A"]["last_error"], "temporary timeout")
            self.assertEqual(health["Source B"]["last_success_at"], 2500)
            self.assertEqual(health["Source B"]["last_attempt_at"], 2500)
            self.assertNotIn("last_error", health["Source B"])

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


    def test_restoring_older_history_does_not_replace_newer_success_or_error_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            guide_path = root / "dist" / "guide.json"
            guide_path.write_text(json.dumps({
                "health": [{
                    "name": "FreeEPG España",
                    "ok": True,
                    "last_attempt_at": 3000,
                    "last_checked_at": 3000,
                    "last_success_at": 3000,
                    "channels_with_programmes": 12,
                }]
            }), encoding="utf-8")
            history = root / "history.json"
            history.write_text(json.dumps({
                "sources": {
                    "FreeEPG España": {
                        "last_attempt_at": 2000,
                        "last_checked_at": 2000,
                        "last_success_at": 1000,
                        "last_error": "old timeout",
                    }
                }
            }), encoding="utf-8")

            restored = restore_source_history(root, history)
            entry = json.loads(guide_path.read_text(encoding="utf-8"))["health"][0]
            self.assertEqual(restored, 1)
            self.assertEqual(entry["last_attempt_at"], 3000)
            self.assertEqual(entry["last_checked_at"], 3000)
            self.assertEqual(entry["last_success_at"], 3000)
            self.assertNotIn("last_error", entry)
            self.assertEqual(entry["channels_with_programmes"], 12)
            self.assertTrue(entry["ok"])

    def test_corrupt_optional_history_cache_does_not_block_guide_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            guide_path = root / "dist" / "guide.json"
            original = {"health": [{"name": "FreeEPG España", "ok": True, "count": 4}]}
            guide_path.write_text(json.dumps(original), encoding="utf-8")
            history = root / "history.json"
            history.write_text("{not valid json", encoding="utf-8")

            restored = restore_source_history(root, history)

            self.assertEqual(restored, 0)
            self.assertEqual(json.loads(guide_path.read_text(encoding="utf-8")), original)

    def test_history_cache_with_invalid_top_level_shape_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            guide_path = root / "dist" / "guide.json"
            original = {"health": [{"name": "Open-EPG Spain", "ok": True}]}
            guide_path.write_text(json.dumps(original), encoding="utf-8")
            history = root / "history.json"
            history.write_text(json.dumps(["invalid", "shape"]), encoding="utf-8")

            self.assertEqual(restore_source_history(root, history), 0)
            self.assertEqual(json.loads(guide_path.read_text(encoding="utf-8")), original)
    def test_oversized_history_cache_is_ignored(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            guide_path = root / "dist" / "guide.json"
            original = {"health": [{"name": "FreeEPG España", "ok": True}]}
            guide_path.write_text(json.dumps(original), encoding="utf-8")
            history = root / "history.json"
            history.write_text(json.dumps({"sources": {}}), encoding="utf-8")

            with patch("scripts.epg_health.MAX_HISTORY_BYTES", 4):
                restored = restore_source_history(root, history)

            self.assertEqual(restored, 0)
            self.assertEqual(json.loads(guide_path.read_text(encoding="utf-8")), original)
    def test_restore_skips_malformed_history_entries_and_guide_health_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            guide_path = root / "dist" / "guide.json"
            guide_path.write_text(json.dumps({
                "health": [None, "invalid", {"name": "FreeEPG España", "ok": True}]
            }), encoding="utf-8")
            history = root / "history.json"
            history.write_text(json.dumps({
                "sources": {
                    "FreeEPG España": {"last_success_at": 1234},
                    "invalid-entry": None,
                    "": {"last_success_at": 9999},
                }
            }), encoding="utf-8")

            restored = restore_source_history(root, history)
            health = json.loads(guide_path.read_text(encoding="utf-8"))["health"]
            self.assertEqual(restored, 1)
            self.assertEqual(health[0]["last_success_at"], 1234)
            self.assertEqual(len(health), 1)

    def test_save_history_skips_malformed_health_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            (root / "dist" / "guide.json").write_text(json.dumps({
                "health": [None, "invalid", {"name": "FreeEPG España", "last_success_at": 1234},
                           {"name": "", "last_success_at": 9999}]
            }), encoding="utf-8")
            history = root / "history.json"

            saved = save_source_history(root, history)

            self.assertEqual(saved, 1)
            self.assertEqual(json.loads(history.read_text(encoding="utf-8")), {
                "sources": {"FreeEPG España": {"last_success_at": 1234}}
            })

    def test_record_source_check_repairs_malformed_health_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            guide_path = root / "dist" / "guide.json"
            guide_path.write_text(json.dumps({"health": [None, "invalid"]}), encoding="utf-8")

            record_source_check(root, "Open-EPG Spain", True, now_ms=1234)

            health = json.loads(guide_path.read_text(encoding="utf-8"))["health"]
            self.assertEqual(health, [{
                "name": "Open-EPG Spain",
                "ok": True,
                "last_attempt_at": 1234,
                "last_checked_at": 1234,
                "last_success_at": 1234,
            }])

    def test_restore_ignores_non_finite_and_boolean_timestamps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            guide_path = root / "dist" / "guide.json"
            guide_path.write_text(json.dumps({
                "health": [{"name": "FreeEPG España", "last_success_at": 2000}]
            }), encoding="utf-8")
            history = root / "history.json"
            history.write_text(
                '{"sources":{"FreeEPG España":{"last_attempt_at":NaN,'
                '"last_checked_at":true,"last_success_at":Infinity}}}',
                encoding="utf-8",
            )

            restore_source_history(root, history)

            entry = json.loads(guide_path.read_text(encoding="utf-8"))["health"][0]
            self.assertNotIn("last_attempt_at", entry)
            self.assertNotIn("last_checked_at", entry)
            self.assertEqual(entry["last_success_at"], 2000)

    def test_restore_accepts_large_integer_timestamps_without_overflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            guide_path = root / "dist" / "guide.json"
            guide_path.write_text('{"health":[{"name":"Open-EPG Spain"}]}', encoding="utf-8")
            history = root / "history.json"
            history.write_text(
                '{"sources":{"Open-EPG Spain":{"last_success_at":' + ("9" * 400) + '}}}',
                encoding="utf-8",
            )

            restored = restore_source_history(root, history)

            entry = json.loads(guide_path.read_text(encoding="utf-8"))["health"][0]
            self.assertEqual(restored, 1)
            self.assertEqual(entry["last_success_at"], int("9" * 400))

    def test_save_history_filters_invalid_timestamps_and_truncates_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            (root / "dist" / "guide.json").write_text(
                '{"health":[{"name":"Open-EPG Spain","last_attempt_at":NaN,'
                '"last_checked_at":true,"last_success_at":1234,"last_error":"'
                + ("x" * 600) + '"}]}',
                encoding="utf-8",
            )
            history = root / "history.json"

            save_source_history(root, history)

            saved = json.loads(history.read_text(encoding="utf-8"))["sources"]["Open-EPG Spain"]
            self.assertNotIn("last_attempt_at", saved)
            self.assertNotIn("last_checked_at", saved)
            self.assertEqual(saved["last_success_at"], 1234)
            self.assertEqual(len(saved["last_error"]), 500)

    def test_retries_temporary_network_errors_then_recovers(self):
        calls = {"count": 0}
        def flaky(request, timeout):
            calls["count"] += 1
            if calls["count"] < 3:
                raise urllib.error.URLError("temporary network failure")
            return io.BytesIO(b"ok")

        response = urlopen_with_retry(
            object(), timeout=1, attempts=3, base_delay=0, opener=flaky
        )
        self.assertEqual(response.read(), b"ok")
        self.assertEqual(calls["count"], 3)

    def test_read_response_limited_accepts_body_at_limit(self):
        self.assertEqual(read_response_limited(io.BytesIO(b"1234"), 4), b"1234")

    def test_read_response_limited_rejects_oversized_body(self):
        with self.assertRaisesRegex(ValueError, "supera el límite"):
            read_response_limited(io.BytesIO(b"12345"), 4)

    def test_read_response_limited_rejects_oversized_content_length_before_read(self):
        class Response:
            headers = {"Content-Length": "500"}
            def read(self, size=-1):
                raise AssertionError("no debe leer un cuerpo que ya excede el límite")

        with self.assertRaisesRegex(ValueError, "supera el límite"):
            read_response_limited(Response(), 100)

    def test_does_not_retry_permanent_http_4xx_errors(self):
        calls = {"count": 0}
        def missing(request, timeout):
            calls["count"] += 1
            raise urllib.error.HTTPError("https://example.test", 404, "Not Found", {}, None)

        with self.assertRaises(urllib.error.HTTPError):
            urlopen_with_retry(object(), attempts=3, base_delay=0, opener=missing)
        self.assertEqual(calls["count"], 1)


if __name__ == "__main__":
    unittest.main()

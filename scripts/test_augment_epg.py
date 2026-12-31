import gzip
import io
import json
import tempfile
import unittest
from pathlib import Path
from datetime import timezone
from types import ModuleType
from unittest.mock import patch

from scripts.augment_epg import augment, build_channel_diagnostics, fetch_feed, merge_programmes


class MergeProgrammesTests(unittest.TestCase):

    def test_channel_diagnostics_cover_mapped_empty_and_unmapped_channels(self):
        catalog = [{"name": f"Channel {i}"} for i in range(3)]
        matches = {"mapped-with-program": 0, "mapped-empty": 1}
        rows = {"mapped-with-program": {
            "event-1": {"title": "Match", "end": 150_000},
            "event-2": {"title": "Expired", "end": 90_000},
        }}
        diagnostics = build_channel_diagnostics(catalog, matches, rows, now_ms=100_000)
        self.assertEqual(diagnostics[0]["status"], "has_valid_events")
        self.assertEqual(diagnostics[0]["valid_events"], 1)
        self.assertEqual(diagnostics[1]["status"], "mapped_no_programmes")
        self.assertEqual(diagnostics[2]["status"], "no_source_mapping")

    def test_secondary_feed_accepts_bounded_gzip_xmltv(self):
        xml = b"<?xml version='1.0'?><tv></tv>"
        with patch(
            "scripts.augment_epg.urlopen_with_retry",
            return_value=io.BytesIO(gzip.compress(xml)),
        ):
            self.assertEqual(fetch_feed("https://example.invalid/feed.xml.gz"), xml)

    def test_secondary_feed_rejects_oversized_compressed_body(self):
        with patch("scripts.augment_epg.MAX_COMPRESSED_BYTES", 4), patch(
            "scripts.augment_epg.urlopen_with_retry",
            return_value=io.BytesIO(b"12345"),
        ):
            with self.assertRaisesRegex(ValueError, "límite"):
                fetch_feed("https://example.invalid/feed.xml")

    def test_secondary_feed_rejects_gzip_expansion_over_limit(self):
        xml = b"<?xml version='1.0'?>" + b" " * 100
        with patch("scripts.augment_epg.MAX_XML_BYTES", 32), patch(
            "scripts.augment_epg.urlopen_with_retry",
            return_value=io.BytesIO(gzip.compress(xml)),
        ):
            with self.assertRaisesRegex(ValueError, "descomprimido"):
                fetch_feed("https://example.invalid/feed.xml.gz")

    def test_valid_secondary_feed_without_channel_matches_is_available_but_uncovered(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp)
            (package / "dist").mkdir()
            (package / "channels.json").write_text(
                json.dumps([{"name": "M+ LaLiga 1"}]), encoding="utf-8"
            )
            (package / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": [], "health": []}), encoding="utf-8"
            )
            fake_engine = ModuleType("epg_engine")
            fake_engine.MADRID = timezone.utc
            fake_engine.parse_xmltv = lambda stream, source, catalog, start_ms, end_ms: ({}, {}, {})
            with patch.dict("sys.modules", {"epg_engine": fake_engine}), patch(
                "scripts.augment_epg.FEEDS", [
                    ("Provider A", "https://example.invalid/a.xml"),
                    ("Provider B", "https://example.invalid/b.xml"),
                ]
            ), patch(
                "scripts.augment_epg.fetch_feed", return_value=b"<?xml version='1.0'?><tv></tv>"
            ):
                stats = augment(package)

            for provider in stats["providers"]:
                self.assertTrue(provider["request_ok"])
                self.assertTrue(provider["ok"])
                self.assertFalse(provider["coverage_ok"])
                self.assertEqual(provider["matched"], 0)

    def test_keeps_existing_on_overlap_and_adds_gap(self):
        existing = [{"start": 100, "end": 200, "title": "Original"}]
        incoming = [
            {"start": 150, "end": 250, "title": "Overlapping backup"},
            {"start": 200, "end": 300, "title": "Next"},
        ]
        merged, added = merge_programmes(existing, incoming)
        self.assertEqual(added, 1)
        self.assertEqual([p["title"] for p in merged], ["Original", "Next"])



    def test_merge_deduplicates_case_and_accent_variants_across_sources(self):
        existing = [{"start": 100, "end": 200, "title": "Información deportiva"}]
        incoming = [
            {"start": 100, "end": 200, "title": "INFORMACION DEPORTIVA"},
            {"start": 200, "end": 300, "title": "Programa siguiente"},
        ]
        merged, added = merge_programmes(existing, incoming)
        self.assertEqual(added, 1)
        self.assertEqual(
            [item["title"] for item in merged],
            ["Información deportiva", "Programa siguiente"],
        )

    def test_merge_ignores_malformed_existing_and_incoming_rows(self):
        existing = [
            {"start": "bad", "end": 200, "title": "Malformed"},
            {"start": 100, "end": 200, "title": "Existing"},
            None,
        ]
        incoming = [
            {"start": True, "end": 300, "title": "Boolean time"},
            {"start": float("nan"), "end": 400, "title": "NaN"},
            {"start": 300, "end": float("inf"), "title": "Infinite"},
            {"start": "300", "end": 400, "title": "String time"},
            {"start": 200, "end": 300, "title": "Valid next"},
            None,
        ]
        merged, added = merge_programmes(existing, incoming)
        self.assertEqual(added, 1)
        self.assertEqual([p["title"] for p in merged], ["Existing", "Valid next"])

    def test_merge_sorts_mixed_malformed_rows_without_raising(self):
        incoming = [
            {"start": "unknown", "end": 20, "title": "Bad"},
            {"start": 30, "end": 40, "title": "Later"},
            {"start": 10, "end": 20, "title": "Earlier"},
        ]
        merged, added = merge_programmes([], incoming)
        self.assertEqual(added, 2)
        self.assertEqual([p["title"] for p in merged], ["Earlier", "Later"])


    def test_merge_rejects_non_string_titles_and_unrepresentable_timestamps(self):
        incoming = [
            {"start": 10, "end": 20, "title": None},
            {"start": 20, "end": 30, "title": 123},
            {"start": 30, "end": 40, "title": " "},
            {"start": 10**1000, "end": 10**1001, "title": "Overflow"},
            {"start": 40, "end": 50, "title": "Valid"},
        ]
        merged, added = merge_programmes([], incoming)
        self.assertEqual(added, 1)
        self.assertEqual([p["title"] for p in merged], ["Valid"])

    def test_deduplicates_same_start_and_title(self):
        programme = {"start": 100, "end": 200, "title": "Same"}
        merged, added = merge_programmes([programme], [programme])
        self.assertEqual(added, 0)
        self.assertEqual(len(merged), 1)

    def test_rejects_invalid_intervals_and_empty_titles(self):
        incoming = [
            {"start": 200, "end": 100, "title": "Inverted"},
            {"start": 100, "end": 200, "title": " "},
            {"start": 100, "end": 200, "title": "Valid"},
        ]
        merged, added = merge_programmes([], incoming)
        self.assertEqual(added, 1)
        self.assertEqual(merged[0]["title"], "Valid")


if __name__ == "__main__":
    unittest.main()

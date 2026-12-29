import unittest
from datetime import datetime, timezone

from scripts.orange_epg import CHANNEL_MAP, merge_programmes, parse_datetime, parse_programme


class OrangeEpgTests(unittest.TestCase):
    def test_known_sports_channel_ids_are_explicitly_mapped(self):
        self.assertEqual(CHANNEL_MAP["11083"], 19)
        self.assertEqual(CHANNEL_MAP["11077"], 24)
        self.assertEqual(CHANNEL_MAP["1023"], 29)
        self.assertEqual(CHANNEL_MAP["1096"], 38)

    def test_parse_datetime_accepts_utc_iso(self):
        expected = int(datetime(2026, 12, 30, tzinfo=timezone.utc).timestamp() * 1000)
        self.assertEqual(parse_datetime("2026-12-30T00:00:00Z"), expected)

    def test_rejects_invalid_programme(self):
        self.assertIsNone(parse_programme(
            {"name": " ", "startDate": "2026-12-30T00:00:00Z", "endDate": "2026-12-30T01:00:00Z"},
            0, 9999999999999,
        ))

    def test_merge_preserves_existing_and_skips_overlap(self):
        existing = [{"start": 100, "end": 200, "title": "Original"}]
        incoming = [
            {"start": 150, "end": 250, "title": "Overlap"},
            {"start": 200, "end": 300, "title": "Next"},
        ]
        merged, added = merge_programmes(existing, incoming)
        self.assertEqual(added, 1)
        self.assertEqual([x["title"] for x in merged], ["Original", "Next"])

    def test_rejects_long_channel_placeholder(self):
        item = {
            "name": "M LALIGA 4",
            "description": "M LALIGA 4",
            "startDate": "2026-12-30T00:00:00Z",
            "endDate": "2026-12-30T04:00:00Z",
            "genres": [{"name": "Programa"}, {"name": "Otros"}],
        }
        self.assertIsNone(parse_programme(item, 0, 9999999999999))

    def test_rejects_channel_information_placeholder(self):
        item = {
            "name": "M Liga de Campeones 6",
            "description": "Información del canal",
            "startDate": "2026-12-30T00:00:00Z",
            "endDate": "2026-12-30T04:00:00Z",
        }
        self.assertIsNone(parse_programme(item, 0, 9999999999999))


if __name__ == "__main__":
    unittest.main()

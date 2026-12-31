import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from scripts.orange_epg import (CHANNEL_MAP, LOOKAHEAD_DAYS, augment, get_channel_catalog, build_channel_diagnostics, collect_programmes, find_unmapped_sports_channels, merge_programmes, parse_datetime, parse_programme)


class OrangeEpgTests(unittest.TestCase):
    def test_rejects_empty_remote_catalogue(self):
        with patch("scripts.orange_epg.request_json", return_value={"response": []}):
            with self.assertRaisesRegex(ValueError, "catálogo vacío"):
                get_channel_catalog()

    def test_rejects_remote_catalogue_without_valid_channel_entries(self):
        with patch(
            "scripts.orange_epg.request_json",
            return_value={"response": [None, {}, {"externalChannelId": True, "name": "Invalid"}]},
        ):
            with self.assertRaisesRegex(ValueError, "sin canales válidos"):
                get_channel_catalog()

    def test_rejects_remote_catalogue_without_verified_channel_ids(self):
        with patch(
            "scripts.orange_epg.request_json",
            return_value={"response": [
                {"externalChannelId": "unknown-1", "name": "Unknown sports"},
                {"externalChannelId": "unknown-2", "name": "Unknown general"},
            ]},
        ):
            with self.assertRaisesRegex(ValueError, "sin IDs previamente verificados"):
                get_channel_catalog()

    def test_known_sports_channel_ids_are_explicitly_mapped(self):
        self.assertEqual(CHANNEL_MAP["11083"], 19)
        self.assertEqual(CHANNEL_MAP["11077"], 24)
        self.assertEqual(CHANNEL_MAP["1023"], 29)
        self.assertEqual(CHANNEL_MAP["1096"], 38)
        self.assertEqual(
            [CHANNEL_MAP[key] for key in ("1059", "11046", "11114", "11115", "11033", "11290", "11291")],
            [17, 18, 22, 23, 26, 27, 28],
        )
        self.assertEqual(
            [CHANNEL_MAP[key] for key in ("11229", "11230", "11231", "11232", "11270")],
            [47, 39, 48, 50, 51],
        )

    def test_new_provider_ids_report_mapped_but_empty_until_orange_has_events(self):
        names = [
            "M+ LaLiga 5", "M+ LaLiga 6", "M+ LaLiga HyperMotion 4",
            "M+ LaLiga HyperMotion 5", "DAZN LaLiga 3", "DAZN LaLiga 4",
            "DAZN LaLiga 5",
        ]
        catalog = [{"name": f"Channel {i}"} for i in range(56)]
        for index, name in zip((17, 18, 22, 23, 26, 27, 28), names):
            catalog[index] = {"name": name}
        source_ids = {"1059", "11046", "11114", "11115", "11033", "11290", "11291"}
        diagnostics = build_channel_diagnostics(catalog, source_ids, {}, now_ms=100_000)
        by_name = {item["channel"]: item for item in diagnostics}
        for name in names:
            self.assertEqual(by_name[name]["status"], "mapped_no_programmes")
            self.assertEqual(by_name[name]["valid_events"], 0)

    def test_channel_diagnostics_distinguish_mapped_empty_and_unmapped(self):
        catalog = [{"name": f"Channel {i}"} for i in range(50)]
        catalog[13] = {"name": "M+ LaLiga 1"}
        catalog[14] = {"name": "M+ LaLiga 2"}
        diagnostics = build_channel_diagnostics(
            catalog, {"11013", "11026"},
            {
                13: [{"title": "Partido real", "end": 150_000}],
                14: [{"title": "Partido ya terminado", "end": 90_000}],
            },
            now_ms=100_000,
        )
        by_name = {item["channel"]: item for item in diagnostics}
        self.assertEqual(by_name["M+ LaLiga 1"]["status"], "has_valid_events")
        self.assertEqual(by_name["M+ LaLiga 1"]["valid_events"], 1)
        self.assertEqual(by_name["M+ LaLiga 2"]["status"], "mapped_no_programmes")
        self.assertEqual(by_name["Channel 15"]["status"], "no_source_mapping")
        self.assertEqual(len(diagnostics), 50)
    def test_augment_records_partial_segment_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            catalog = [{"name": f"Channel {i}"} for i in range(50)]
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": [], "health": []}), encoding="utf-8"
            )
            remote_catalog = [
                {"externalChannelId": source_id, "name": f"Orange channel {source_id}"}
                for source_id in CHANNEL_MAP
            ]
            with patch("scripts.orange_epg.get_channel_catalog", return_value=remote_catalog), \
                 patch("scripts.orange_epg.collect_programmes", return_value=({}, 20, 1)):
                stats = augment(root)
            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            health = next(item for item in guide["health"] if item["name"] == "Orange TV EPG")
            self.assertEqual(LOOKAHEAD_DAYS, 7)
            self.assertEqual(stats["segments_total"], 21)
            self.assertEqual(stats["window_days"], 7)
            self.assertEqual(stats["segments_ok"], 20)
            self.assertEqual(stats["segments_failed"], 1)
            self.assertEqual(health["segments_ok"], 20)
            self.assertEqual(health["segments_failed"], 1)
            self.assertEqual(health["segments_total"], 21)
            self.assertEqual(health["window_days"], 7)

    def test_catalogue_outage_keeps_verified_schedule_fetch_operational_and_marks_degradation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            catalog = [{"name": f"Channel {i}"} for i in range(56)]
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": [], "health": []}), encoding="utf-8"
            )
            with patch(
                "scripts.orange_epg.get_channel_catalog",
                side_effect=ValueError("respuesta no JSON"),
            ), patch(
                "scripts.orange_epg.collect_programmes",
                return_value=({}, 21, 0),
            ):
                stats = augment(root)

            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            health = next(item for item in guide["health"] if item["name"] == "Orange TV EPG")
            self.assertTrue(stats["ok"])
            self.assertTrue(stats["degraded"])
            self.assertTrue(stats["request_ok"])
            self.assertFalse(stats["catalog_ok"])
            self.assertIn("respuesta no JSON", stats["catalog_error"])
            self.assertTrue(health["ok"])
            self.assertTrue(health["degraded"])
            self.assertTrue(health["request_ok"])
            self.assertFalse(health["catalog_ok"])
            self.assertIn("respuesta no JSON", health["catalog_error"])
            self.assertEqual(health["segments_ok"], 21)
            self.assertEqual(health["segments_failed"], 0)
            self.assertEqual(health["catalog_channels"], len(CHANNEL_MAP))

    def test_unmapped_sports_channels_are_reported_but_never_auto_mapped(self):
        provider_catalog = [
            {"externalChannelId": "9001", "name": "DAZN MotoGP"},
            {"externalChannelId": "9002", "name": "DAZN Baloncesto 2"},
            {"externalChannelId": "9003", "name": "M+ Liga de Campeones 6"},
            {"externalChannelId": "11013", "name": "M+ LaLiga 1"},
            {"externalChannelId": "9004", "name": "Canal Cocina"},
            {"externalChannelId": "9001", "name": "DAZN MotoGP"},
        ]
        candidates = find_unmapped_sports_channels(provider_catalog)
        self.assertEqual(
            [(item["source_id"], item["display_name"]) for item in candidates],
            [
                ("9002", "DAZN Baloncesto 2"),
                ("9001", "DAZN MotoGP"),
                ("9003", "M+ Liga de Campeones 6"),
            ],
        )
        self.assertTrue(all(item["current_or_upcoming_rows"] == 0 for item in candidates))
        self.assertNotIn("9001", CHANNEL_MAP)
        self.assertNotIn("9002", CHANNEL_MAP)

        now = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
        now_ms = int(now.timestamp() * 1000)
        start = (now + timedelta(hours=1)).isoformat()
        end = (now + timedelta(hours=2)).isoformat()
        payload = [{
            "channelExternalId": "9001",
            "programs": [
                {"name": "DAZN MotoGP", "startDate": start, "endDate": end},
                {"name": "MotoGP: Gran Premio de prueba", "startDate": start, "endDate": end},
            ],
        }]

        def fake_request(url):
            return payload if url.endswith("_1.json") else []

        with patch("scripts.orange_epg.request_json", side_effect=fake_request):
            mapped, ok, failed = collect_programmes(
                set(), [now.date()], now_ms - 6 * 60 * 60 * 1000,
                now_ms + 3 * 24 * 60 * 60 * 1000,
                unmatched_sports_channels=candidates,
                now_ms=now_ms,
            )
        motogp = next(item for item in candidates if item["source_id"] == "9001")
        self.assertEqual(mapped, {})
        self.assertEqual(ok, 3)
        self.assertEqual(failed, 0)
        self.assertEqual(motogp["programme_rows"], 1)
        self.assertEqual(motogp["current_or_upcoming_rows"], 1)
        self.assertEqual(motogp["sample_titles"], ["MotoGP: Gran Premio de prueba"])

    def test_supplemental_window_uses_seven_days(self):
        self.assertEqual(LOOKAHEAD_DAYS, 7)

    def test_parse_datetime_accepts_utc_iso(self):
        expected = int(datetime(2026, 12, 30, tzinfo=timezone.utc).timestamp() * 1000)
        self.assertEqual(parse_datetime("2026-12-30T00:00:00Z"), expected)

    def test_rejects_invalid_programme(self):
        self.assertIsNone(parse_programme(
            {"name": " ", "startDate": "2026-12-30T00:00:00Z", "endDate": "2026-12-30T01:00:00Z"},
            0, 9999999999999,
        ))

    def test_rejects_channel_name_and_pending_update_placeholders(self):
        item = {
            "name": "DAZN Moto GP",
            "description": "Información pendiente de actualización. Programación próximamente disponible.",
            "startDate": "2026-12-30T13:00:00Z",
            "endDate": "2026-12-30T14:00:00Z",
        }
        self.assertIsNone(parse_programme(item, 0, 9999999999999, "DAZN MotoGP"))
        item["name"] = "LaLiga EA SPORTS: Partido de prueba"
        item["description"] = "Encuentro de fútbol"
        self.assertIsNotNone(parse_programme(item, 0, 9999999999999, "DAZN MotoGP"))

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

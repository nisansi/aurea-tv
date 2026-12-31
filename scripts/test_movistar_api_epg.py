import json
import tempfile
import unittest
from datetime import datetime, timedelta

from scripts.movistar_api_epg import (
    MADRID, CHANNEL_NAME_MAP, channel_index, merge, parse_epoch_ms, parse_event, augment,
    _list_payload, _valid_show, fetch_channel_catalog, fetch_channel_day,
)


class MovistarApiEpgTests(unittest.TestCase):
    def test_explicit_sports_channel_mapping(self):
        self.assertEqual(channel_index("M+ LALIGA 5"), 17)
        self.assertEqual(channel_index("LALIGA TV HYPERMOTION 3"), 21)
        self.assertEqual(channel_index("DAZN LALIGA 4"), 27)
        self.assertEqual(channel_index("M+ LIGA DE CAMPEONES 10"), 38)
        self.assertEqual(channel_index("DAZN MOTOGP"), 47)
        self.assertEqual(
            [channel_index(name) for name in (
                "DAZN BALONCESTO 2", "DAZN BALONCESTO 3",
                "M+ BALONCESTO 2", "M+ BALONCESTO 3",
                "M+ BALONCESTO 4", "M+ BALONCESTO 5",
            )],
            [50, 51, 52, 53, 54, 55],
        )
        self.assertEqual(channel_index("Canal desconocido"), None)

    def test_empty_wrapped_api_lists_remain_empty(self):
        self.assertEqual(_list_payload({"data": []}, ("data", "programs")), [])
        self.assertEqual(_list_payload({"programs": []}, ("data", "programs")), [])
        self.assertEqual(_list_payload({"channels": []}, ("data", "channels")), [])

    def test_api_unwrappers_preserve_empty_catalog_and_schedule(self):
        from unittest.mock import patch
        with patch("scripts.movistar_api_epg.request_json", return_value={"data": []}):
            self.assertEqual(fetch_channel_catalog(), [])
            self.assertEqual(fetch_channel_day("channel", datetime(2026, 12, 31, tzinfo=MADRID)), [])

    def test_parse_epoch_milliseconds_and_seconds(self):
        self.assertEqual(parse_epoch_ms(1798592400), 1798592400000)
        self.assertEqual(parse_epoch_ms("1798592400000"), 1798592400000)
        self.assertIsNone(parse_epoch_ms("invalid"))
        self.assertIsNone(parse_epoch_ms(float("nan")))
        self.assertIsNone(parse_epoch_ms(float("inf")))
        self.assertIsNone(parse_epoch_ms(float("-inf")))
        self.assertIsNone(parse_epoch_ms(True))

    def test_valid_show_rejects_extreme_integer_timestamps_without_raising(self):
        huge = 10 ** 10000
        self.assertFalse(_valid_show({"start": huge, "end": huge + 1, "title": "Huge"}))
        self.assertFalse(_valid_show({"start": 1, "end": huge, "title": "Huge end"}))
        self.assertTrue(_valid_show({"start": 1, "end": 2, "title": "Valid"}))

    def test_valid_show_rejects_non_numeric_and_non_finite_timestamps(self):
        self.assertFalse(_valid_show({"start": float("nan"), "end": 2, "title": "NaN"}))
        self.assertFalse(_valid_show({"start": 1, "end": float("inf"), "title": "Infinity"}))
        self.assertFalse(_valid_show({"start": True, "end": 2, "title": "Boolean"}))

    def test_merge_discards_malformed_existing_and_incoming_rows(self):
        existing = [
            {"start": 100, "end": 200, "title": "Keep"},
            {"start": "bad", "end": 300, "title": "Bad timestamp"},
            {"start": 300, "end": float("nan"), "title": "Non-finite"},
            None,
            {"start": 400, "end": 500, "title": ""},
        ]
        incoming = [
            {"start": 200, "end": 300, "title": "Valid next"},
            {"start": 250, "end": 350, "title": "Overlaps existing"},
            {"start": True, "end": 600, "title": "Boolean time"},
            None,
        ]
        merged, added = merge(existing, incoming)
        self.assertEqual([item["title"] for item in merged], ["Keep", "Valid next"])
        self.assertEqual(added, 1)

    def test_parse_real_event_and_reject_channel_filler(self):
        now = datetime.now(MADRID)
        start = int((now + timedelta(hours=1)).timestamp() * 1000)
        end = start + 90 * 60 * 1000
        event = parse_event(
            {"Titulo": "LaLiga: Valencia - Villarreal", "FechaHoraInicio": start,
             "FechaHoraFin": end, "Resena": "Partido de fútbol"},
            "M+ LALIGA 2", start - 1000, end + 1000,
        )
        self.assertEqual(event["title"], "LaLiga: Valencia - Villarreal")
        self.assertEqual(event["description"], "Partido de fútbol")
        self.assertIsNone(parse_event(
            {"Titulo": "M+ LALIGA 2", "FechaHoraInicio": start, "FechaHoraFin": end},
            "M+ LALIGA 2", start - 1000, end + 1000,
        ))


    def test_parse_event_filters_channel_name_with_hd_sd_suffix(self):
        for suffix in ("HD", "SD"):
            event = {
                "Titulo": "M+ LALIGA 2",
                "FechaHoraInicio": 1798650000000,
                "FechaHoraFin": 1798653600000,
            }
            self.assertIsNone(parse_event(
                event, f"M+ LALIGA 2 {suffix}", 0, 9999999999999
            ))

    def test_reject_invalid_or_out_of_window_event(self):
        self.assertIsNone(parse_event(
            {"Titulo": "Partido", "FechaHoraInicio": 1000, "FechaHoraFin": 500},
            "DAZN 1", 0, 10000,
        ))
        self.assertIsNone(parse_event(
            {"Titulo": "Partido", "FechaHoraInicio": 1000, "FechaHoraFin": 2000},
            "DAZN 1", 3000, 4000,
        ))

    def test_parse_event_ignores_non_object_payloads(self):
        self.assertIsNone(parse_event(None, "DAZN 1", 0, 10000))
        self.assertIsNone(parse_event("not-an-event", "DAZN 1", 0, 10000))

    def test_parse_event_rejects_boolean_timestamps_and_overlong_programmes(self):
        now = datetime.now(MADRID)
        start = int((now + timedelta(hours=1)).timestamp() * 1000)
        end = start + 25 * 60 * 60 * 1000
        self.assertIsNone(parse_event(
            {"Titulo": "Partido real", "FechaHoraInicio": True,
             "FechaHoraFin": end},
            "DAZN 1", start - 1000, end + 1000,
        ))
        self.assertIsNone(parse_event(
            {"Titulo": "Partido real", "FechaHoraInicio": start,
             "FechaHoraFin": end},
            "DAZN 1", start - 1000, end + 1000,
        ))

    def test_merge_preserves_existing_and_avoids_overlaps(self):
        existing = [{"start": 100, "end": 200, "title": "Original"}]
        incoming = [
            {"start": 150, "end": 250, "title": "Overlap"},
            {"start": 200, "end": 300, "title": "Next"},
        ]
        merged, added = merge(existing, incoming)
        self.assertEqual(added, 1)
        self.assertEqual([x["title"] for x in merged], ["Original", "Next"])

    def test_augment_reports_unmapped_sports_channel_ids_without_importing_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            import pathlib
            root = pathlib.Path(tmp)
            (root / "dist").mkdir()
            catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": []}), encoding="utf-8"
            )
            stats = augment(
                root,
                channels_payload=[
                    {"CodCadenaTv": "MOTOGP_EXTRA", "Nombre": "DAZN MotoGP Extra"},
                    {"CodCadenaTv": "CHAMP_11", "Nombre": "M+ Liga de Campeones 11"},
                    {"CodCadenaTv": "GENERAL", "Nombre": "Canal general"},
                ],
                fetcher=lambda channel_id, day: [],
            )
            expected = [
                {"source_id": "MOTOGP_EXTRA", "display_name": "DAZN MotoGP Extra"},
                {"source_id": "CHAMP_11", "display_name": "M+ Liga de Campeones 11"},
            ]
            self.assertEqual(stats["unmatched_sports_channels"], expected)
            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            health = next(item for item in guide["health"] if item["name"] == "Movistar OTT API EPG")
            self.assertEqual(health["unmatched_sports_channels"], expected)
            self.assertEqual(guide["channels"], [])

    def test_augment_skips_channels_already_well_covered(self):
        with tempfile.TemporaryDirectory() as tmp:
            import pathlib
            root = pathlib.Path(tmp)
            (root / "dist").mkdir()
            now = datetime.now(MADRID)
            start = int((now + timedelta(hours=1)).timestamp() * 1000)
            end = start + 60 * 60 * 1000
            covered = [{"start": start + i * 2 * 60 * 60 * 1000,
                        "end": end + i * 2 * 60 * 60 * 1000, "title": f"Show {i}"}
                       for i in range(10)]
            guide = {"channels": [{"name": "M+ LaLiga 1", "shows": covered},
                                  {"name": "M+ LaLiga 2", "shows": []}], "matched": []}
            catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
            catalog[13] = {"name": "M+ LaLiga 1", "aliases": []}
            catalog[14] = {"name": "M+ LaLiga 2", "aliases": []}
            (root / "dist" / "guide.json").write_text(json.dumps(guide), encoding="utf-8")
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            calls = []
            def fake_fetch(channel_id, day):
                calls.append(channel_id)
                return []
            stats = augment(
                root,
                channels_payload=[{"CodCadenaTv": "MLIGA", "Nombre": "M+ LALIGA"},
                                  {"CodCadenaTv": "MLIG1", "Nombre": "M+ LALIGA 2"}],
                fetcher=fake_fetch,
            )
            self.assertEqual(stats["api_channels_matched"], 2)
            self.assertEqual(stats["api_channels_queried"], 1)
            self.assertEqual(stats["channels_skipped_as_already_covered"], ["M+ LaLiga 1"])
            health = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))["health"]
            diagnostics = next(item for item in health if item["name"] == "Movistar OTT API EPG")["channel_diagnostics"]
            skipped = next(item for item in diagnostics if item["channel"] == "M+ LaLiga 1")
            self.assertEqual(skipped["status"], "skipped_covered")
            self.assertEqual(skipped["requests_ok"], 0)
            self.assertEqual(skipped["requests_total"], 0)
            api_health = next(item for item in health if item["name"] == "Movistar OTT API EPG")
            self.assertEqual(api_health["channels_skipped_as_already_covered"], ["M+ LaLiga 1"])
            self.assertTrue(api_health["request_ok"])
            self.assertEqual(api_health["request_coverage_percent"], 100.0)
            self.assertEqual(calls, ["MLIG1", "MLIG1", "MLIG1"])

    def test_augment_diagnostics_exclude_recently_expired_api_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            import pathlib
            root = pathlib.Path(tmp)
            (root / "dist").mkdir()
            catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
            catalog[14] = {"name": "M+ LaLiga 2", "aliases": []}
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": []}), encoding="utf-8"
            )
            now = datetime.now(MADRID)
            start = int((now - timedelta(hours=2)).timestamp() * 1000)
            end = int((now - timedelta(hours=1)).timestamp() * 1000)

            def fake_fetch(channel_id, day):
                return [{"Titulo": "Partido ya terminado", "FechaHoraInicio": start,
                         "FechaHoraFin": end}]

            augment(
                root,
                channels_payload=[{"CodCadenaTv": "MLIG1", "Nombre": "M+ LALIGA 2"}],
                fetcher=fake_fetch,
            )
            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            health = next(item for item in guide["health"] if item["name"] == "Movistar OTT API EPG")
            diagnostic = next(item for item in health["channel_diagnostics"] if item["channel"] == "M+ LaLiga 2")
            self.assertEqual(diagnostic["valid_events"], 0)
            self.assertEqual(diagnostic["status"], "mapped_no_programmes")
            self.assertEqual(health["channels_with_programmes"], 0)
            self.assertEqual(guide.get("matched", []), [])

    def test_augment_reports_partial_request_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            import pathlib
            root = pathlib.Path(tmp)
            (root / "dist").mkdir()
            catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
            catalog[14] = {"name": "M+ LaLiga 2", "aliases": []}
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": []}), encoding="utf-8"
            )
            today = datetime.now(MADRID).date()

            def flaky_fetch(channel_id, day):
                if day.date() == today:
                    raise RuntimeError("temporary API outage")
                return []

            stats = augment(
                root,
                channels_payload=[{"CodCadenaTv": "MLIG1", "Nombre": "M+ LALIGA 2"}],
                fetcher=flaky_fetch,
            )
            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            health = next(item for item in guide["health"] if item["name"] == "Movistar OTT API EPG")
            self.assertEqual(stats["requests_ok"], 2)
            self.assertEqual(len(stats["errors"]), 1)
            self.assertTrue(health["ok"])
            self.assertTrue(health["degraded"])
            self.assertTrue(health["catalog_ok"])
            self.assertAlmostEqual(health["request_coverage_percent"], 66.7, places=1)
            self.assertEqual(health["request_errors_count"], 1)
            self.assertIn("temporary API outage", health["request_error_samples"][0])
            diagnostic = next(
                item for item in health["channel_diagnostics"]
                if item["channel"] == "M+ LaLiga 2"
            )
            self.assertEqual(diagnostic["status"], "partial_source_error")
            self.assertEqual(diagnostic["requests_ok"], 2)
            self.assertEqual(diagnostic["requests_total"], 3)

    def test_augment_merges_only_mapped_api_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            import pathlib
            root = pathlib.Path(tmp)
            (root / "dist").mkdir()
            guide = {"channels": [{"name": "M+ LaLiga 2", "shows": []}], "matched": []}
            catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
            catalog[14] = {"name": "M+ LaLiga 2", "aliases": []}
            (root / "dist" / "guide.json").write_text(json.dumps(guide), encoding="utf-8")
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")

            now = datetime.now(MADRID)
            start = int((now + timedelta(hours=1)).timestamp() * 1000)
            end = start + 60 * 60 * 1000
            calls = []
            def fake_fetch(channel_id, day):
                calls.append((channel_id, day.date()))
                return [{"Titulo": "Partido de prueba", "FechaHoraInicio": start,
                         "FechaHoraFin": end}]
            stats = augment(
                root,
                channels_payload=[{"CodCadenaTv": "MLIG1", "Nombre": "M+ LALIGA 2"},
                                  {"CodCadenaTv": "OTHER", "Nombre": "Canal sin mapear"}],
                fetcher=fake_fetch,
            )
            updated = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            self.assertEqual(stats["api_channels_matched"], 1)
            self.assertEqual(stats["requests_ok"], 3)
            self.assertEqual(stats["added_programmes"], 1)
            self.assertEqual(stats["channel_diagnostics"][0]["raw_events"], 3)
            self.assertEqual(stats["channel_diagnostics"][0]["added_events"], 1)
            self.assertEqual(stats["channel_diagnostics"][0]["status"], "has_valid_events")
            self.assertEqual(updated["channels"][0]["shows"][0]["title"], "Partido de prueba")
            health = next(item for item in updated["health"] if item["name"] == "Movistar OTT API EPG")
            diagnostics = {item["channel"]: item for item in health["channel_diagnostics"]}
            self.assertEqual(diagnostics["M+ LaLiga 2"]["status"], "has_valid_events")
            self.assertEqual(diagnostics["M+ LaLiga 2"]["valid_events"], 3)
            self.assertEqual(diagnostics["Channel 13"]["status"], "no_source_mapping")
            self.assertEqual(len(health["channel_diagnostics"]), 50)
            self.assertEqual(len(calls), 3)


    def test_secondary_basketball_channels_map_to_the_extended_catalogue(self):
        import pathlib
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "dist").mkdir()
            names = [f"Channel {i}" for i in range(50)] + [
                "DAZN Baloncesto 2", "DAZN Baloncesto 3",
                "M+ Baloncesto 2", "M+ Baloncesto 3",
                "M+ Baloncesto 4", "M+ Baloncesto 5",
            ]
            catalog = [{"name": name, "aliases": []} for name in names]
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": []}), encoding="utf-8"
            )
            source_names = [
                "DAZN BALONCESTO 2", "DAZN BALONCESTO 3",
                "M+ BALONCESTO 2", "M+ BALONCESTO 3",
                "M+ BALONCESTO 4", "M+ BALONCESTO 5",
            ]
            payload = [
                {"CodCadenaTv": f"BASKET_{index}", "Nombre": name}
                for index, name in enumerate(source_names, start=2)
            ]
            calls = []
            stats = augment(
                root,
                channels_payload=payload,
                fetcher=lambda channel_id, day: calls.append(channel_id) or [],
            )
            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            health = next(item for item in guide["health"] if item["name"] == "Movistar OTT API EPG")
            diagnostics = {item["channel"]: item for item in health["channel_diagnostics"]}
            self.assertEqual(stats["api_channels_matched"], 6)
            self.assertEqual(stats["api_channels_queried"], 6)
            self.assertEqual(stats["requests_ok"], 18)
            self.assertEqual(len(calls), 18)
            self.assertEqual(
                [diagnostics[name]["source_ids"][0] for name in names[50:]],
                [f"BASKET_{index}" for index in range(2, 8)],
            )
            self.assertTrue(all(diagnostics[name]["status"] == "mapped_no_programmes" for name in names[50:]))


    def test_augment_marks_partial_channel_request_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            import pathlib
            root = pathlib.Path(tmp)
            (root / "dist").mkdir()
            catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
            catalog[14] = {"name": "M+ LaLiga 2", "aliases": []}
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": []}), encoding="utf-8"
            )
            calls = []

            def flaky_fetch(channel_id, day):
                calls.append(day.date())
                if day.date() == datetime.now(MADRID).date():
                    raise RuntimeError("temporary API outage")
                return []

            stats = augment(
                root,
                channels_payload=[{"CodCadenaTv": "MLIG1", "Nombre": "M+ LALIGA 2"}],
                fetcher=flaky_fetch,
            )
            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            health = next(item for item in guide["health"] if item["name"] == "Movistar OTT API EPG")
            diagnostic = next(
                item for item in health["channel_diagnostics"]
                if item["channel"] == "M+ LaLiga 2"
            )
            self.assertEqual(len(calls), 3)
            self.assertEqual(stats["requests_ok"], 2)
            self.assertEqual(stats["requests_total"], 3)
            self.assertEqual(diagnostic["requests_ok"], 2)
            self.assertEqual(diagnostic["requests_total"], 3)
            self.assertEqual(diagnostic["status"], "partial_source_error")
            self.assertEqual(health["request_errors_count"], 1)


    def test_augment_marks_channel_source_error_when_every_request_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            import pathlib
            root = pathlib.Path(tmp)
            (root / "dist").mkdir()
            catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
            catalog[14] = {"name": "M+ LaLiga 2", "aliases": []}
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": []}), encoding="utf-8"
            )

            def failed_fetch(channel_id, day):
                raise RuntimeError("API unavailable")

            stats = augment(
                root,
                channels_payload=[{"CodCadenaTv": "MLIG1", "Nombre": "M+ LALIGA 2"}],
                fetcher=failed_fetch,
            )
            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            health = next(item for item in guide["health"] if item["name"] == "Movistar OTT API EPG")
            diagnostic = next(
                item for item in health["channel_diagnostics"]
                if item["channel"] == "M+ LaLiga 2"
            )
            self.assertEqual(stats["requests_ok"], 0)
            self.assertEqual(stats["requests_total"], 3)
            self.assertEqual(diagnostic["status"], "source_error")
            self.assertEqual(diagnostic["requests_ok"], 0)
            self.assertEqual(diagnostic["requests_total"], 3)


    def test_augment_counts_non_list_api_responses_as_request_errors(self):
        for malformed in (None, {}, "not-a-list", 7):
            with self.subTest(payload=repr(malformed)):
                with tempfile.TemporaryDirectory() as tmp:
                    import pathlib
                    root = pathlib.Path(tmp)
                    (root / "dist").mkdir()
                    catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
                    catalog[14] = {"name": "M+ LaLiga 2", "aliases": []}
                    (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
                    (root / "dist" / "guide.json").write_text(
                        json.dumps({"channels": [], "matched": []}), encoding="utf-8"
                    )

                    stats = augment(
                        root,
                        channels_payload=[
                            {"CodCadenaTv": "MLIG1", "Nombre": "M+ LALIGA 2"}
                        ],
                        fetcher=lambda channel_id, day: malformed,
                    )
                    guide = json.loads(
                        (root / "dist" / "guide.json").read_text(encoding="utf-8")
                    )
                    health = next(
                        item for item in guide["health"]
                        if item["name"] == "Movistar OTT API EPG"
                    )
                    diagnostic = next(
                        item for item in health["channel_diagnostics"]
                        if item["channel"] == "M+ LaLiga 2"
                    )
                    self.assertEqual(stats["requests_ok"], 0)
                    self.assertEqual(stats["requests_total"], 3)
                    self.assertEqual(len(stats["errors"]), 3)
                    self.assertFalse(health["ok"])
                    self.assertEqual(health["request_errors_count"], 3)
                    self.assertEqual(diagnostic["status"], "source_error")
                    self.assertEqual(diagnostic["requests_ok"], 0)
                    self.assertEqual(diagnostic["requests_total"], 3)

    def test_augment_rejects_malformed_package_structures_before_writing(self):
        import pathlib
        malformed_cases = [
            ("catalog-not-list", {"guide": {"channels": [], "matched": []}, "catalog": {}}),
            ("catalog-row-without-name", {
                "guide": {"channels": [], "matched": []},
                "catalog": [{"name": "Valid"}, {"aliases": []}],
            }),
            ("guide-channels-not-list", {
                "guide": {"channels": {}, "matched": []},
                "catalog": [{"name": f"Channel {i}", "aliases": []} for i in range(56)],
            }),
            ("guide-row-not-object", {
                "guide": {"channels": ["bad-row"], "matched": []},
                "catalog": [{"name": f"Channel {i}", "aliases": []} for i in range(56)],
            }),
        ]
        for label, payload in malformed_cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                (root / "dist").mkdir()
                guide_path = root / "dist" / "guide.json"
                original_guide = json.dumps(payload["guide"])
                guide_path.write_text(original_guide, encoding="utf-8")
                (root / "channels.json").write_text(
                    json.dumps(payload["catalog"]), encoding="utf-8"
                )
                with self.assertRaises(ValueError):
                    augment(root, channels_payload=[], fetcher=lambda channel_id, day: [])
                self.assertEqual(guide_path.read_text(encoding="utf-8"), original_guide)

    def test_augment_rejects_non_list_ott_catalogue_payload(self):
        import pathlib
        for malformed in ({}, "channels", 7):
            with self.subTest(payload=repr(malformed)), tempfile.TemporaryDirectory() as tmp:
                root = pathlib.Path(tmp)
                (root / "dist").mkdir()
                guide_path = root / "dist" / "guide.json"
                original = json.dumps({"channels": [], "matched": []})
                guide_path.write_text(original, encoding="utf-8")
                catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(56)]
                (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
                with self.assertRaises(ValueError):
                    augment(root, channels_payload=malformed)
                self.assertEqual(guide_path.read_text(encoding="utf-8"), original)

if __name__ == "__main__":
    unittest.main()

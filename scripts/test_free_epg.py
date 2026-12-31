import gzip
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.free_epg import augment, build_catalog_lookup, parse_feed, read_feed


class FreeEpgTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)
        self.now_ms = int(self.now.timestamp() * 1000)
        self.start = self.now_ms + 60 * 60 * 1000
        self.end = self.start + 60 * 60 * 1000
        self.catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
        self.catalog[16] = {"name": "M+ LaLiga 4", "aliases": ["Movistar LaLiga 4"]}
        self.catalog[30] = {"name": "M+ Liga de Campeones 2", "aliases": []}

    def test_verified_legacy_alias_is_not_used_when_it_collides(self):
        catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
        catalog[13] = {"name": "M+ LaLiga 1", "aliases": []}
        catalog[14] = {"name": "M+ LaLiga 2", "aliases": []}
        catalog[49] = {"name": "Other channel", "aliases": ["M+ LaLigaTV", "M+ LaLigaTV 2"]}
        lookup = build_catalog_lookup(catalog)
        self.assertEqual(lookup["mlaligatv"], {13, 49})
        self.assertEqual(lookup["mlaligatv2"], {14, 49})
        self.assertNotEqual(len(lookup["mlaligatv"]), 1)
        self.assertNotEqual(len(lookup["mlaligatv2"]), 1)

    def test_strips_only_explicit_spanish_feed_prefix(self):
        from scripts.free_epg import normalize_name
        self.assertEqual(normalize_name("ES - DAZN 3"), normalize_name("DAZN 3"))
        self.assertEqual(normalize_name("ESP: M+ Liga de Campeones 2"), normalize_name("M+ Liga de Campeones 2"))
        self.assertNotEqual(normalize_name("US - DAZN 3"), normalize_name("DAZN 3"))
        self.assertNotEqual(normalize_name("ES DAZN 3"), normalize_name("DAZN 3"))

    def test_build_catalog_lookup_keeps_ambiguous_aliases(self):
        catalog = [
            {"name": "Channel A", "aliases": ["Shared name"]},
            {"name": "Channel B", "aliases": ["Shared name"]},
        ]
        lookup = build_catalog_lookup(catalog)
        self.assertEqual(lookup["sharedname"], {0, 1})

    def test_matches_only_exact_unambiguous_channel_display_names(self):
        xml = f"""<?xml version="1.0"?><tv>
          <channel id="laliga4"><display-name>M+ LaLiga 4 HD</display-name></channel>
          <channel id="champions2"><display-name>M+ Liga de Campeones 2</display-name></channel>
          <channel id="wrong"><display-name>LaLiga 4</display-name></channel>
          <programme channel="laliga4" start="{datetime.fromtimestamp(self.start/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}" stop="{datetime.fromtimestamp(self.end/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}">
            <title>Partido de liga: Equipo A - Equipo B</title><desc>Partido real</desc>
          </programme>
          <programme channel="laliga4" start="{datetime.fromtimestamp(self.start/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}" stop="{datetime.fromtimestamp(self.end/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}">
            <title>M+ LaLiga 4</title>
          </programme>
          <programme channel="champions2" start="{datetime.fromtimestamp(self.start/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}" stop="{datetime.fromtimestamp(self.end/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}">
            <title>Fuera de emisión</title>
          </programme>
          <programme channel="wrong" start="{datetime.fromtimestamp(self.start/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}" stop="{datetime.fromtimestamp(self.end/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}">
            <title>Must not be mapped</title>
          </programme>
        </tv>""".encode()
        incoming, diagnostics, stats = parse_feed(
            xml, self.catalog, self.now_ms - 1, self.end + 1, now_ms=self.now_ms
        )
        self.assertEqual(list(incoming), [16])
        self.assertEqual(incoming[16][0]["title"], "Partido de liga: Equipo A - Equipo B")
        self.assertEqual(incoming[16][0]["description"], "Partido real")
        self.assertEqual(diagnostics[16]["status"], "has_valid_events")
        self.assertEqual(diagnostics[30]["status"], "mapped_no_programmes")
        self.assertEqual(stats["channels_with_programmes"], 1)
        self.assertEqual(stats["discarded"]["placeholder"], 2)
        self.assertEqual(stats["discarded"]["unmapped_channel"], 1)

    def test_reports_unmatched_sports_names_without_importing_them(self):
        catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
        start = datetime.fromtimestamp(self.start / 1000, timezone.utc).strftime("%Y%m%d%H%M%S +0000")
        end = datetime.fromtimestamp(self.end / 1000, timezone.utc).strftime("%Y%m%d%H%M%S +0000")
        xml = f"""<?xml version="1.0"?><tv>
          <channel id="mlig4"><display-name>ES - M+ LaLigaTV 4</display-name></channel>
          <programme channel="mlig4" start="{start}" stop="{end}">
            <title>LaLiga: Equipo A - Equipo B</title>
          </programme>
        </tv>""".encode()
        incoming, _diagnostics, stats = parse_feed(
            xml, catalog, self.now_ms - 1, self.end + 1, now_ms=self.now_ms
        )
        self.assertEqual(incoming, {})
        self.assertEqual(stats["unmatched_sports_channels"], [{
            "source_id": "mlig4",
            "display_name": "ES - M+ LaLigaTV 4",
            "programme_rows": 1,
            "current_or_upcoming_rows": 1,
            "sample_titles": ["LaLiga: Equipo A - Equipo B"],
        }])
        self.assertEqual(stats["discarded"]["unmapped_channel"], 1)

    def test_imports_only_five_verified_legacy_sports_channel_aliases(self):
        catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
        catalog[13] = {"name": "M+ LaLiga 1", "aliases": []}
        catalog[19] = {"name": "M+ LaLiga HyperMotion 1", "aliases": []}
        catalog[20] = {"name": "M+ LaLiga HyperMotion 2", "aliases": []}
        catalog[14] = {"name": "M+ LaLiga 2", "aliases": []}
        catalog[15] = {"name": "M+ LaLiga 3", "aliases": []}
        channels = [
            ("smartbank1", "ES - LaLiga SmartbankTV", 19, "LALIGA HYPERMOTION (T26/27): CE Sabadell - UD Las Palmas"),
            ("smartbank2", "ES - LaLiga SmartbankTV 2", 20, "LALIGA HYPERMOTION (T26/27): Granada CF - UD Almería"),
            ("laliga2", "ES - M+ LaLigaTV 2", 14, "LALIGA EA SPORTS (T26/27): Villarreal CF - Sevilla FC"),
            ("laliga3", "ES - M+ LaLigaTV 3", 15, "LALIGA EA SPORTS (T26/27): Real Madrid - Getafe CF"),
            ("laliga1", "ES - M+ LaLigaTV", 13, "Copa del Rey Mapfre (T26/27): Zamora - Real Betis"),
        ]
        rows = ['<?xml version="1.0"?><tv>']
        for channel_id, display, _index, _title in channels:
            rows.append(f'<channel id="{channel_id}"><display-name>{display}</display-name></channel>')
        for channel_id, display, index, title in channels:
            start = datetime.fromtimestamp(self.start / 1000, timezone.utc).strftime("%Y%m%d%H%M%S +0000")
            end = datetime.fromtimestamp(self.end / 1000, timezone.utc).strftime("%Y%m%d%H%M%S +0000")
            generic_title = {
                13: "M+ LaLigaTV",
                19: "LALIGA TV HYPERMOTION",
                20: "LALIGA TV HYPERMOTION 2",
                14: "M+ LaLiga 2",
                15: "M+ LaLiga 3",
            }[index]
            rows.append(f'<programme channel="{channel_id}" start="{start}" stop="{end}"><title>{generic_title}</title></programme>')
            rows.append(f'<programme channel="{channel_id}" start="{start}" stop="{end}"><title>{title}</title></programme>')
        rows.append('</tv>')
        incoming, diagnostics, stats = parse_feed(
            "".join(rows).encode(), catalog, self.now_ms - 1, self.end + 1, now_ms=self.now_ms
        )
        self.assertEqual(set(incoming), {13, 14, 15, 19, 20})
        self.assertEqual(stats["source_channels_mapped"], 5)
        self.assertEqual(stats["channels_with_programmes"], 5)
        self.assertEqual(stats["verified_aliases_enabled"], 5)
        self.assertEqual(stats["discarded"]["placeholder"], 5)
        self.assertEqual([incoming[index][0]["title"] for index in (19, 20, 14, 15, 13)], [
            item[3] for item in channels
        ])
        self.assertEqual(diagnostics[13]["source_ids"], ["laliga1"])
        self.assertEqual(diagnostics[19]["source_ids"], ["smartbank1"])
        self.assertEqual(diagnostics[20]["source_ids"], ["smartbank2"])

    def test_excludes_dazn_motogp_feed_rows_with_unrelated_general_schedule(self):
        catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
        catalog[47] = {"name": "DAZN MotoGP", "aliases": []}
        xml = b'''<?xml version="1.0"?><tv>
          <channel id="DAZNMotoGP.es"><display-name>ES - DAZN MotoGP</display-name></channel>
          <programme channel="DAZNMotoGP.es" start="20261230130000 +0000" stop="20261230140000 +0000"><title>Informativo territorial 2</title></programme>
          <programme channel="DAZNMotoGP.es" start="20261230140000 +0000" stop="20261230150000 +0000"><title>Directo al grano</title></programme>
        </tv>'''
        incoming, diagnostics, stats = parse_feed(
            xml, catalog, self.now_ms - 1, self.end + 1, now_ms=self.now_ms
        )
        self.assertNotIn(47, incoming)
        self.assertEqual(stats["excluded_channel_ids"], {
            "DAZNMotoGP.es": "El feed entrega programación general no relacionada con MotoGP"
        })
        self.assertEqual(stats["discarded"]["excluded_channel"], 2)
        self.assertEqual(diagnostics[47]["status"], "excluded_unverified_source")
        self.assertEqual(diagnostics[47]["source_ids"], ["DAZNMotoGP.es"])

    def test_ambiguous_display_name_is_not_imported(self):
        catalog = [
            {"name": "Channel A", "aliases": ["Shared channel"]},
            {"name": "Channel B", "aliases": ["Shared channel"]},
        ]
        xml = b'''<?xml version="1.0"?><tv><channel id="shared"><display-name>Shared channel</display-name></channel>
        <programme channel="shared" start="20261230130000 +0000" stop="20261230140000 +0000"><title>Show</title></programme></tv>'''
        incoming, diagnostics, stats = parse_feed(
            xml, catalog, self.now_ms - 1, self.end + 1, now_ms=self.now_ms
        )
        self.assertEqual(incoming, {})
        self.assertEqual(stats["identity_mismatches"], 1)
        self.assertEqual(diagnostics[0]["status"], "no_source_mapping")

    def test_successful_empty_feed_is_a_query_success_without_coverage(self):
        xml = b'<?xml version="1.0"?><tv><channel id="other"><display-name>Unknown Channel</display-name></channel></tv>'
        incoming, diagnostics, stats = parse_feed(
            xml, self.catalog, self.now_ms - 1, self.end + 1, now_ms=self.now_ms
        )
        self.assertEqual(incoming, {})
        self.assertEqual(stats["channels_with_programmes"], 0)
        self.assertTrue(all(item["status"] == "no_source_mapping" for item in diagnostics))

    def test_read_feed_decompresses_gzip(self):
        xml = b'<?xml version="1.0"?><tv><channel id="x"><display-name>Channel</display-name></channel></tv>'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "feed.xml.gz"
            path.write_bytes(gzip.compress(xml))
            self.assertEqual(read_feed(path), xml)

    def test_rejects_non_xmltv_documents(self):
        with self.assertRaises(ValueError):
            parse_feed(b"<html>not an xmltv</html>", self.catalog, self.now_ms, self.end)

    def test_empty_or_unmapped_feed_is_rejected_without_mutating_guide(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            (root / "channels.json").write_text(json.dumps(self.catalog), encoding="utf-8")
            guide_path = root / "dist" / "guide.json"
            original = {"channels": [], "matched": [], "health": [{"name": "Other", "ok": True}]}
            guide_path.write_text(json.dumps(original), encoding="utf-8")
            feed = root / "empty.xml"
            feed.write_text(
                '<?xml version="1.0"?><tv><channel id="unknown"><display-name>Unknown</display-name></channel></tv>',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "no contiene programación actual o futura"):
                augment(root, feed, now=self.now)
            self.assertEqual(json.loads(guide_path.read_text(encoding="utf-8")), original)

    def test_main_returns_failure_when_feed_import_fails(self):
        from unittest.mock import patch
        from scripts import free_epg
        with patch.object(free_epg, "augment", side_effect=ValueError("bad feed")), \
             patch.object(free_epg, "record_source_check"):
            with patch("sys.argv", ["free_epg.py", "--package", ".", "--xml", "missing.xml"]):
                self.assertEqual(free_epg.main(), 1)

    def test_augment_merges_only_non_overlapping_valid_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            (root / "channels.json").write_text(json.dumps(self.catalog), encoding="utf-8")
            existing = [{"start": self.start, "end": self.end, "title": "Existing match"}]
            guide = {
                "channels": [{"name": "M+ LaLiga 4", "shows": existing}],
                "matched": [], "health": [],
            }
            (root / "dist" / "guide.json").write_text(json.dumps(guide), encoding="utf-8")
            next_start = self.end
            next_end = next_start + 60 * 60 * 1000
            xml = f"""<?xml version="1.0"?><tv>
              <channel id="laliga4"><display-name>M+ LaLiga 4</display-name></channel>
              <channel id="basket2"><display-name>ES - DAZN Baloncesto 2</display-name></channel>
              <channel id="clubfeed"><display-name>ES - LALIGA - Athletic Club</display-name></channel>
              <programme channel="laliga4" start="{datetime.fromtimestamp(self.start/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}" stop="{datetime.fromtimestamp(self.end/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}"><title>Overlapping</title></programme>
              <programme channel="laliga4" start="{datetime.fromtimestamp(next_start/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}" stop="{datetime.fromtimestamp(next_end/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}"><title>Next match</title></programme>
              <programme channel="basket2" start="{datetime.fromtimestamp(self.start/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}" stop="{datetime.fromtimestamp(self.end/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}"><title>NBA: Boston Celtics - Los Angeles Lakers</title></programme>
              <programme channel="clubfeed" start="{datetime.fromtimestamp(self.start/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}" stop="{datetime.fromtimestamp(self.end/1000,timezone.utc).strftime('%Y%m%d%H%M%S +0000')}"><title>LaLiga: Athletic Club - Real Madrid</title></programme>
            </tv>""".encode()
            feed = root / "feed.xml.gz"
            feed.write_bytes(gzip.compress(xml))
            stats = augment(root, feed, now=self.now)
            saved = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            shows = saved["channels"][0]["shows"]
            self.assertEqual(stats["added_programmes"], 1)
            self.assertEqual([item["title"] for item in shows], ["Existing match", "Next match"])
            health = next(item for item in saved["health"] if item["name"] == "FreeEPG España")
            self.assertTrue(health["request_ok"])
            self.assertTrue(health["coverage_ok"])
            self.assertTrue(health["degraded"])
            self.assertTrue(stats["degraded"])
            self.assertEqual(len(health["unmatched_active_sports_channels"]), 1)
            self.assertEqual(health["channels_with_programmes"], 1)
            self.assertIn("unmatched_sports_channels", health)
            self.assertEqual(len(health["unmatched_sports_channels"]), 2)
            candidate = next(item for item in health["unmatched_sports_channels"] if item["source_id"] == "basket2")
            self.assertEqual(candidate["source_id"], "basket2")
            self.assertEqual(candidate["display_name"], "ES - DAZN Baloncesto 2")
            self.assertIn("NBA: Boston Celtics - Los Angeles Lakers", candidate["sample_titles"])


if __name__ == "__main__":
    unittest.main()

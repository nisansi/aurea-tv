import gzip
import json
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from pathlib import Path

from scripts.open_epg import CHANNEL_MAP, LOOKAHEAD_DAYS, augment, build_channel_diagnostics, parse_feed, parse_xmltv_time


class OpenEpgTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)
        self.start = int(self.now.timestamp() * 1000)
        self.end = int((self.now.timestamp() + LOOKAHEAD_DAYS * 86400) * 1000)

    def test_daily_feed_is_filtered_for_a_seven_day_window(self):
        self.assertEqual(LOOKAHEAD_DAYS, 7)
        self.assertEqual(self.end - self.start, 7 * 86400 * 1000)

    def test_explicit_mappings_cover_named_spanish_sports_feeds(self):
        self.assertEqual(CHANNEL_MAP["DAZN1.es"], 42)
        self.assertEqual(CHANNEL_MAP["MPlusLaLiga2.es"], 14)
        self.assertEqual(CHANNEL_MAP["MPlusLigaDeCampeones8.es"], 36)
        self.assertNotIn("MotoGP.es", CHANNEL_MAP)


    def test_secondary_basketball_ids_require_exact_verified_provider_identity(self):
        xml = '''<?xml version="1.0"?><tv>
          <channel id="DAZNBaloncesto2.es"><display-name>DAZN Baloncesto 2.es</display-name></channel>
          <channel id="MPlusBaloncesto3.es"><display-name>M+ Baloncesto 3.es</display-name></channel>
          <channel id="MPlusBaloncesto4.es"><display-name>M+ Baloncesto 4.es</display-name></channel>
          <channel id="MPlusBaloncesto5.es"><display-name>M+ Baloncesto 5.es</display-name></channel>
          <programme start="20261230130000 +0100" stop="20261230140000 +0100" channel="DAZNBaloncesto2.es">
            <title>NBA: Phoenix Suns - Philadelphia 76ers</title>
          </programme>
          <programme start="20261230150000 +0100" stop="20261230160000 +0100" channel="MPlusBaloncesto3.es">
            <title>Euroliga: París - Estrella Roja</title>
          </programme>
          <programme start="20261230170000 +0100" stop="20261230180000 +0100" channel="MPlusBaloncesto4.es">
            <title>Euroliga: ASVEL - Olympiacos</title>
          </programme>
          <programme start="20261230190000 +0100" stop="20261230200000 +0100" channel="MPlusBaloncesto5.es">
            <title>Euroliga: Bayern Munich - Besiktas</title>
          </programme>
        </tv>'''.encode("utf-8")
        rows, stats = parse_feed(xml, self.start, self.end)
        self.assertEqual(rows[50][0]["title"], "NBA: Phoenix Suns - Philadelphia 76ers")
        self.assertEqual(rows[53][0]["title"], "Euroliga: París - Estrella Roja")
        self.assertEqual(rows[54][0]["title"], "Euroliga: ASVEL - Olympiacos")
        self.assertEqual(rows[55][0]["title"], "Euroliga: Bayern Munich - Besiktas")
        self.assertEqual(stats["identity_mismatches"], 0)

    def test_unmapped_sports_ids_are_reported_without_being_imported(self):
        xml = b'''<?xml version="1.0"?><tv>
          <channel id="MotoGP.es"><display-name>Moto GP.es</display-name></channel>
          <channel id="LaLigaTeam.es"><display-name>ES - LALIGA - Athletic Club</display-name></channel>
          <programme start="20261230130000 +0100" stop="20261230140000 +0100" channel="MotoGP.es">
            <title>MotoGP: Gran Premio de prueba</title>
          </programme>
        </tv>'''
        rows, stats = parse_feed(xml, self.start, self.end)
        self.assertEqual(rows, {})
        self.assertEqual(stats["mapped_source_channels"], 0)
        self.assertEqual(stats["unmatched_sports_channels"], [{
            "source_id": "MotoGP.es",
            "display_name": "Moto GP.es",
            "programme_rows": 1,
            "current_or_upcoming_rows": 1,
            "sample_titles": ["MotoGP: Gran Premio de prueba"],
        }])

    def test_channel_diagnostics_report_mapped_empty_and_unmapped(self):
        catalog = [{"name": f"Channel {i}"} for i in range(50)]
        catalog[43] = {"name": "DAZN 2"}
        catalog[14] = {"name": "M+ LaLiga 2"}
        diagnostics = build_channel_diagnostics(
            catalog, ["DAZN2.es"],
            {43: [{"title": "Match", "end": self.start + 3_600_000}]},
            now_ms=self.start,
        )
        self.assertEqual(diagnostics[43]["status"], "has_valid_events")
        self.assertEqual(diagnostics[14]["status"], "no_source_mapping")
        self.assertEqual(len(diagnostics), 50)

    def test_channel_diagnostics_ignore_only_expired_events(self):
        catalog = [{"name": f"Channel {i}"} for i in range(50)]
        catalog[43] = {"name": "DAZN 2"}
        diagnostics = build_channel_diagnostics(
            catalog, ["DAZN2.es"],
            {43: [{"title": "Expired", "end": self.start - 1}]},
            now_ms=self.start,
        )
        self.assertEqual(diagnostics[43]["valid_events"], 0)
        self.assertEqual(diagnostics[43]["status"], "mapped_no_programmes")

    def test_xmltv_timezone_offsets_are_respected(self):
        value = parse_xmltv_time("20261230130000 +0100")
        expected = int(datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
        self.assertEqual(value, expected)
        self.assertIsNone(parse_xmltv_time("not-a-date"))

    def test_parses_valid_events_and_discards_placeholders(self):
        xml = b'''<?xml version="1.0" encoding="UTF-8"?>
        <tv>
          <channel id="DAZN2.es"><display-name>DAZN 2.es</display-name></channel>
          <channel id="unknown.es"><display-name>Unknown</display-name></channel>
          <programme start="20261230130000 +0100" stop="20261230140000 +0100" channel="DAZN2.es">
            <title>Premier League: Partido de prueba</title><desc>Partido de prueba</desc>
          </programme>
          <programme start="20261230140000 +0100" stop="20261230150000 +0100" channel="DAZN2.es">
            <title>DAZN 2.es</title>
          </programme>
          <programme start="20261230150000 +0100" stop="20261230160000 +0100" channel="unknown.es">
            <title>No debe entrar</title>
          </programme>
        </tv>'''
        rows, stats = parse_feed(xml, self.start, self.end)
        self.assertEqual(len(rows[43]), 1)
        self.assertEqual(rows[43][0]["title"], "Premier League: Partido de prueba")
        self.assertEqual(stats["discarded"]["placeholder"], 1)

    def test_filters_no_broadcast_placeholder_titles(self):
        xml = '''<?xml version="1.0"?><tv>
          <channel id="DAZN2.es"><display-name>DAZN 2.es</display-name></channel>
          <programme start="20261230130000 +0100" stop="20261230140000 +0100" channel="DAZN2.es"><title>Fuera de emisión</title></programme>
          <programme start="20261230140000 +0100" stop="20261230150000 +0100" channel="DAZN2.es"><title>Sin señal</title></programme>
          <programme start="20261230150000 +0100" stop="20261230160000 +0100" channel="DAZN2.es"><title>Partido de Premier League</title></programme>
        </tv>'''.encode("utf-8")
        rows, stats = parse_feed(xml, self.start, self.end)
        self.assertEqual(len(rows[43]), 1)
        self.assertEqual(rows[43][0]["title"], "Partido de Premier League")
        self.assertEqual(stats["discarded"]["placeholder"], 2)

    def test_filters_channel_name_as_generic_programme_placeholder(self):
        xml = b'''<?xml version="1.0"?><tv>
          <channel id="MPlusLigaDeCampeones2.es"><display-name>M+ Liga de Campeones 2.es</display-name></channel>
          <programme start="20261230130000 +0100" stop="20261230140000 +0100" channel="MPlusLigaDeCampeones2.es">
            <title>M+ Liga Campeones 2</title><desc>M+ Liga Campeones 2</desc>
          </programme>
          <programme start="20261230140000 +0100" stop="20261230150000 +0100" channel="MPlusLigaDeCampeones2.es">
            <title>UEFA Champions League: Partido de prueba</title>
          </programme>
        </tv>'''
        rows, stats = parse_feed(xml, self.start, self.end)
        self.assertEqual(len(rows[30]), 1)
        self.assertEqual(rows[30][0]["title"], "UEFA Champions League: Partido de prueba")
        self.assertEqual(stats["discarded"]["placeholder"], 1)

    def test_rejects_mapped_id_when_display_name_does_not_match(self):
        xml = b'''<?xml version="1.0"?><tv>
          <channel id="DAZN2.es"><display-name>DAZN 3.es</display-name></channel>
          <programme start="20261230130000 +0100" stop="20261230140000 +0100" channel="DAZN2.es">
            <title>Programa que no debe asignarse a DAZN 2</title>
          </programme>
        </tv>'''
        rows, stats = parse_feed(xml, self.start, self.end)
        self.assertEqual(rows, {})
        self.assertEqual(stats["mapped_source_channels"], 0)
        self.assertEqual(stats["identity_mismatches"], 1)
        self.assertEqual(stats["identity_mismatch_channels"], [
            {"source_id": "DAZN2.es", "display_name": "DAZN 3.es"}
        ])
        diagnostics = build_channel_diagnostics(
            [{"name": f"Channel {i}"} for i in range(50)],
            [], {}, now_ms=self.start,
            identity_mismatch_channels=stats["identity_mismatch_channels"],
        )
        self.assertEqual(diagnostics[43]["status"], "identity_mismatch")
        self.assertEqual(diagnostics[43]["identity_mismatch_ids"], ["DAZN2.es"])

    def test_accepts_matching_id_and_display_name(self):
        xml = b'''<?xml version="1.0"?><tv>
          <channel id="DAZN2.es"><display-name>DAZN 2.es</display-name></channel>
          <programme start="20261230130000 +0100" stop="20261230140000 +0100" channel="DAZN2.es">
            <title>Premier League</title>
          </programme>
        </tv>'''
        rows, stats = parse_feed(xml, self.start, self.end)
        self.assertEqual(len(rows[43]), 1)
        self.assertEqual(stats["identity_mismatches"], 0)

    def test_accepts_all_explicit_m_plus_id_display_name_pairs(self):
        pairs = [
            ("MPlusLaLiga2.es", "M+ LaLiga 2.es"),
            ("MPlusLALIGA3.es", "M+ LALIGA 3.es"),
            ("MPlusLALIGA4.es", "M+ LALIGA 4.es"),
            ("MPlusLALIGATV.es", "M+ LALIGA.es"),
            ("MPlusLigaDeCampeones.es", "M+ Liga de Campeones.es"),
            ("MPlusLigaDeCampeones2.es", "M+ Liga de Campeones 2.es"),
            ("MPlusLigaDeCampeones3.es", "M+ Liga de Campeones 3.es"),
            ("MPlusLigaDeCampeones4.es", "M+ Liga de Campeones 4.es"),
            ("MPlusLigaDeCampeones5.es", "M+ Liga de Campeones 5.es"),
            ("MPlusLigaDeCampeones8.es", "M+ Liga de Campeones 8.es"),
            ("MPlusLigaDeCampeones9.es", "M+ Liga de Campeones 9.es"),
            ("MPlusLigaDeCampeones10.es", "M+ Liga de Campeones 10.es"),
        ]
        channels = "".join(
            f'<channel id="{channel_id}"><display-name>{display_name}</display-name></channel>'
            for channel_id, display_name in pairs
        )
        rows, stats = parse_feed(
            f'<?xml version="1.0"?><tv>{channels}</tv>'.encode(),
            self.start, self.end,
        )
        self.assertEqual(rows, {})
        self.assertEqual(stats["mapped_source_channels"], 12)
        self.assertEqual(stats["identity_mismatches"], 0)
        self.assertEqual(stats["identity_mismatch_channels"], [])


    def test_does_not_add_overlapping_or_duplicate_programmes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            catalog = [{"name": f"Channel {i}"} for i in range(50)]
            catalog[43] = {"name": "DAZN 2"}
            existing = [{"start": self.start, "end": self.start + 3600000, "title": "Existing"}]
            guide = {"channels": [{"name": "DAZN 2", "shows": existing}], "matched": [], "health": []}
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(json.dumps(guide), encoding="utf-8")
            xml = f'''<?xml version="1.0"?><tv>
              <channel id="DAZN2.es"><display-name>DAZN 2.es</display-name></channel>
              <programme start="20261230120000 +0000" stop="20261230130000 +0000" channel="DAZN2.es"><title>Overlapping</title></programme>
              <programme start="20261230130000 +0000" stop="20261230140000 +0000" channel="DAZN2.es"><title>Next</title></programme>
            </tv>'''.encode()
            feed_path = root / "feed.xml.gz"
            feed_path.write_bytes(gzip.compress(xml))
            result = augment(root, feed_path, now=self.now)
            saved = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
            titles = [item["title"] for item in saved["channels"][0]["shows"]]
            self.assertEqual(result["added_programmes"], 1)
            self.assertEqual(titles, ["Existing", "Next"])
            health = next(item for item in saved["health"] if item["name"] == "Open-EPG Spain")
            diagnostics = {item["channel"]: item for item in health["channel_diagnostics"]}
            self.assertEqual(diagnostics["DAZN 2"]["status"], "has_valid_events")
            self.assertEqual(len(health["channel_diagnostics"]), 50)
            self.assertTrue(health["request_ok"])
            self.assertTrue(health["coverage_ok"])
            # Source coverage counts valid feed rows even when merge rejects overlaps.
            self.assertEqual(health["channels_with_programmes"], 1)
            self.assertEqual(health["parsed_programmes"], 2)

    def test_main_returns_failure_when_feed_import_fails(self):
        from unittest.mock import patch
        from scripts import open_epg
        with patch.object(open_epg, "augment", side_effect=ValueError("bad feed")), \
             patch.object(open_epg, "record_source_check"):
            with patch("sys.argv", ["open_epg.py", "--package", ".", "--xml", "missing.xml"]):
                self.assertEqual(open_epg.main(), 1)

    def test_empty_feed_is_rejected_without_mutating_the_published_guide(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            catalog = [{"name": f"Channel {i}"} for i in range(50)]
            catalog[43] = {"name": "DAZN 2"}
            guide = {"channels": [], "matched": [], "health": []}
            guide_path = root / "dist" / "guide.json"
            original = json.dumps(guide)
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            guide_path.write_text(original, encoding="utf-8")
            xml = b'<?xml version="1.0"?><tv><channel id="DAZN2.es"><display-name>DAZN 2.es</display-name></channel></tv>'
            feed_path = root / "feed.xml"
            feed_path.write_bytes(xml)
            with self.assertRaisesRegex(ValueError, "no contiene programación utilizable"):
                augment(root, feed_path, now=self.now)
            self.assertEqual(guide_path.read_text(encoding="utf-8"), original)

    def test_load_xml_rejects_oversized_compressed_file(self):
        from scripts.open_epg import load_xml
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "feed.gz"
            path.write_bytes(gzip.compress(b'<?xml version="1.0"?><tv/>'))
            with patch("scripts.open_epg.MAX_COMPRESSED_BYTES", 4):
                with self.assertRaisesRegex(ValueError, "comprimida"):
                    load_xml(path)

    def test_load_xml_limits_expanded_gzip_size(self):
        from scripts.open_epg import load_xml
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "feed.gz"
            path.write_bytes(gzip.compress(b'<?xml version="1.0"?><tv>' + b" " * 2048 + b"</tv>"))
            with patch("scripts.open_epg.MAX_XML_BYTES", 128):
                with self.assertRaisesRegex(ValueError, "descomprimido"):
                    load_xml(path)

    def test_load_xml_rejects_oversized_plain_xml(self):
        from scripts.open_epg import load_xml
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "feed.xml"
            path.write_bytes(b'<?xml version="1.0"?><tv>' + b" " * 2048 + b"</tv>")
            with patch("scripts.open_epg.MAX_XML_BYTES", 128):
                with self.assertRaisesRegex(ValueError, "XML permitido"):
                    load_xml(path)

    def test_rejects_bad_or_unrecognized_documents(self):
        with self.assertRaises(ValueError):
            parse_feed(b"<html>not an xmltv</html>", self.start, self.end)


    def test_augment_reports_unmatched_active_sports_feeds_as_degraded(self):
        xml = b'''<?xml version="1.0"?><tv>
          <channel id="DAZN2.es"><display-name>DAZN 2.es</display-name></channel>
          <channel id="MotoGP.es"><display-name>Moto GP.es</display-name></channel>
          <programme start="20261230130000 +0100" stop="20261230140000 +0100" channel="DAZN2.es">
            <title>Premier League: Partido de prueba</title>
          </programme>
          <programme start="20261230150000 +0100" stop="20261230160000 +0100" channel="MotoGP.es">
            <title>MotoGP: Gran Premio de prueba</title>
          </programme>
          <programme start="20261230170000 +0100" stop="20261230180000 +0100" channel="LaLigaTeam.es">
            <title>LaLiga: Athletic Club - Real Madrid</title>
          </programme>
        </tv>'''
        catalog = [{"name": f"Channel {index}", "aliases": []} for index in range(50)]
        catalog[43] = {"name": "DAZN 2", "aliases": []}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "dist").mkdir()
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": [], "health": []}), encoding="utf-8"
            )
            with patch("scripts.open_epg.load_xml", return_value=xml):
                stats = augment(root, root / "feed.xml", now=self.now)
            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
        health = next(item for item in guide["health"] if item["name"] == "Open-EPG Spain")
        self.assertTrue(health["ok"])
        self.assertTrue(health["degraded"])
        self.assertTrue(stats["degraded"])
        self.assertEqual(len(health["unmatched_sports_channels"]), 2)
        self.assertEqual(len(health["unmatched_active_sports_channels"]), 1)
        self.assertEqual(
            health["unmatched_active_sports_channels"][0]["source_id"], "MotoGP.es"
        )
        self.assertEqual(guide["channels"][0]["shows"][0]["title"], "Premier League: Partido de prueba")


if __name__ == "__main__":
    unittest.main()

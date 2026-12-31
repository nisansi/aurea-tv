import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from datetime import date, datetime, timedelta, timezone
import xml.etree.ElementTree as ET

from scripts.movistarplus_epg import (
    CHANNEL_MAP, HTML_CHANNEL_MAP, HTML_CHANNEL_NAMES, LANDING_CHANNEL_MAP, FILLER_TITLES, LIVE_MAX_AGE_MS, LOOKAHEAD_DAYS, HTML_LOOKAHEAD_DAYS, build_channel_diagnostics, catalog_name_map, merge_programmes, normalize, is_placeholder_title, parse_channel_landing_page, parse_channel_landing_page_data, parse_movistar_page, parse_programme, parse_xmltv_time, augment,
)


class MovistarPlusEpgTests(unittest.TestCase):
    def test_xmltv_and_html_lookahead_windows_are_seven_and_three_days(self):
        self.assertEqual(LOOKAHEAD_DAYS, 7)
        self.assertEqual(HTML_LOOKAHEAD_DAYS, 3)

    def test_sports_channel_ids_match_aurea_catalog(self):
        self.assertEqual(CHANNEL_MAP["mliga"], 13)
        self.assertEqual(CHANNEL_MAP["mligs"], 19)
        self.assertEqual(CHANNEL_MAP["daznli"], 24)
        self.assertEqual(CHANNEL_MAP["chapio"], 29)
        self.assertEqual(CHANNEL_MAP["mvf1"], 46)
        self.assertEqual(
            [CHANNEL_MAP[key] for key in ("dazb2", "dazb3", "mbalc2", "mbalc3", "mbalc4", "mbalc5")],
            [50, 51, 52, 53, 54, 55],
        )

    def test_parse_xmltv_timezone(self):
        self.assertEqual(parse_xmltv_time("20261229040000 +0000"), 1798516800000)

    def test_catalog_alias_discovery_is_exact_and_unambiguous(self):
        catalog = [
            {"name": "M+ LaLiga 4", "aliases": ["Movistar LaLiga 4"]},
            {"name": "M+ Liga de Campeones 6", "aliases": ["Movistar Liga de Campeones 6"]},
            {"name": "DAZN LaLiga 3", "aliases": ["DAZN LaLiga 3"]},
            {"name": "Canal X", "aliases": ["Nombre duplicado"]},
            {"name": "Canal Y", "aliases": ["Nombre duplicado"]},
        ]
        lookup = catalog_name_map(catalog)
        self.assertEqual(lookup[normalize("Movistar LaLiga 4 HD")], 0)
        self.assertEqual(lookup[normalize("Movistar Liga de Campeones 6 SD")], 1)
        self.assertEqual(lookup[normalize("DAZN LaLiga 3")], 2)
        self.assertNotIn(normalize("Nombre duplicado"), lookup)


    def test_dazn_motogp_slug_is_not_imported_when_public_endpoint_identity_is_unstable(self):
        # The public search index exposes a DAZN MotoGP page, but the live
        # schedule endpoint returned a different channel page on 30 Dec–1 Jan.
        # Keep the channel unmapped until the scraper receives a stable
        # identity-verified page rather than recording repeated source errors.
        self.assertNotIn("dazmot", HTML_CHANNEL_MAP)

    def test_channel_diagnostics_distinguish_empty_from_unmapped(self):
        catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(16)]
        root = ET.fromstring(
            '<tv><programme channel="xml-a" start="20261229040000 +0000" '
            'stop="20261229060000 +0000"><title>Real match</title></programme></tv>'
        )
        now_ms = int(datetime(2026, 12, 29, 5, tzinfo=timezone.utc).timestamp() * 1000)
        html_end = int(datetime(2026, 12, 29, 7, tzinfo=timezone.utc).timestamp() * 1000)
        diagnostics = build_channel_diagnostics(
            catalog,
            {"xml-a": "Provider A", "xml-b": "Provider B"},
            {"xml-a": 13, "xml-b": 14},
            root, 0, 9999999999999, {14: [{"title": "HTML match", "end": html_end}]},
            now_ms=now_ms,
        )
        self.assertEqual(diagnostics[0]["status"], "has_data")
        self.assertEqual(diagnostics[0]["xmltv_valid_in_window"], 1)
        self.assertEqual(diagnostics[1]["status"], "has_data")
        self.assertEqual(diagnostics[1]["html_valid_in_window"], 1)
        self.assertEqual(diagnostics[2]["status"], "no_source_mapping")

    def test_channel_diagnostics_report_failed_official_page_queries(self):
        catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
        catalog[30] = {"name": "M+ Liga de Campeones 2", "aliases": []}
        catalog[44] = {"name": "DAZN 3", "aliases": []}
        catalog[45] = {"name": "DAZN 4", "aliases": []}
        root = ET.fromstring("<tv />")
        diagnostics = build_channel_diagnostics(
            catalog, {}, {}, root, 0, 9999999999999, {},
            now_ms=int(datetime(2026, 12, 30, 12, tzinfo=timezone.utc).timestamp() * 1000),
            html_errors={
                "chap1:2026-12-30": "HTTP 503",
                "landing:chap1": "Timeout",
                "dazn3:2026-12-30": "HTTP 503",
                "dazn4:2026-12-30": "HTTP 503",
            },
        )
        by_name = {item["channel"]: item for item in diagnostics}
        self.assertEqual(by_name["M+ Liga de Campeones 2"]["status"], "source_error")
        self.assertEqual(by_name["M+ Liga de Campeones 2"]["source_errors"], 2)
        self.assertEqual(by_name["DAZN 3"]["status"], "source_error")
        self.assertEqual(by_name["DAZN 3"]["source_errors"], 1)
        self.assertEqual(by_name["DAZN 4"]["status"], "source_error")
        self.assertEqual(by_name["DAZN 4"]["source_errors"], 1)

    def test_channel_diagnostics_mark_partial_page_failures_without_losing_valid_data(self):
        catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(50)]
        catalog[44] = {"name": "DAZN 3", "aliases": []}
        now_ms = int(datetime(2026, 12, 30, 12, tzinfo=timezone.utc).timestamp() * 1000)
        end = now_ms + 60 * 60 * 1000
        diagnostics = build_channel_diagnostics(
            catalog, {}, {}, ET.fromstring("<tv />"), 0, end + 1000,
            {44: [{"title": "Partido", "start": now_ms, "end": end}]},
            now_ms=now_ms, html_errors={"dazn3:2026-12-31": "HTTP 502"},
        )
        dazn3 = next(item for item in diagnostics if item["channel"] == "DAZN 3")
        self.assertEqual(dazn3["status"], "partial_source_error")
        self.assertEqual(dazn3["html_valid_in_window"], 1)
        self.assertEqual(dazn3["source_errors"], 1)

    def test_channel_diagnostics_ignore_expired_xmltv_and_html_events(self):
        catalog = [{"name": f"Channel {i}", "aliases": []} for i in range(16)]
        root = ET.fromstring(
            '<tv><programme channel="xml-a" start="20261229010000 +0000" '
            'stop="20261229020000 +0000"><title>Expired XML event</title></programme>'
            '<programme channel="xml-b" start="20261229010000 +0000" '
            'stop="20261229020000 +0000"><title>Expired XML event</title></programme></tv>'
        )
        now_ms = int(datetime(2026, 12, 29, 5, tzinfo=timezone.utc).timestamp() * 1000)
        html_end = int(datetime(2026, 12, 29, 4, tzinfo=timezone.utc).timestamp() * 1000)
        diagnostics = build_channel_diagnostics(
            catalog, {"xml-a": "Provider A", "xml-b": "Provider B"},
            {"xml-a": 13, "xml-b": 14}, root, 0, 9999999999999,
            {14: [{"title": "Expired HTML event", "end": html_end}]}, now_ms=now_ms,
        )
        self.assertEqual(diagnostics[0]["status"], "mapped_but_empty")
        self.assertEqual(diagnostics[0]["xmltv_valid_in_window"], 0)
        self.assertEqual(diagnostics[1]["status"], "mapped_but_empty")
        self.assertEqual(diagnostics[1]["html_valid_in_window"], 0)

    def test_augment_persists_channel_diagnostics_in_guide_health(self):
        now = datetime.now(timezone.utc)
        start = (now - timedelta(minutes=30)).strftime("%Y%m%d%H%M%S +0000")
        end = (now + timedelta(minutes=30)).strftime("%Y%m%d%H%M%S +0000")
        payload = f"""<tv>
          <channel id="mliga"><display-name>M+ LALIGA</display-name></channel>
          <channel id="mlig1"><display-name>M+ LALIGA 2</display-name></channel>
          <programme channel="mliga" start="{start}" stop="{end}"><title>Partido de prueba</title></programme>
          <programme channel="mlig1" start="{start}" stop="{end}"><title>M+ LALIGA 2</title></programme>
        </tv>""".encode("utf-8")
        catalog = [{"name": f"Canal {index}", "aliases": []} for index in range(50)]
        catalog[13] = {"name": "M+ LaLiga 1", "aliases": []}
        catalog[14] = {"name": "M+ LaLiga 2", "aliases": []}
        catalog[17] = {"name": "M+ LaLiga 5", "aliases": []}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "dist").mkdir()
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "health": []}), encoding="utf-8"
            )
            with patch("scripts.movistarplus_epg.collect_html_channels", return_value=({}, {})), \
                 patch("scripts.movistarplus_epg.collect_channel_landing_pages", return_value=({}, {}, {})):
                augment(root, payload=payload)
            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
        health = next(item for item in guide["health"] if item["name"] == "Movistar Plus EPG")
        diagnostics = {item["channel"]: item for item in health["channel_diagnostics"]}
        self.assertEqual(diagnostics["M+ LaLiga 1"]["status"], "has_data")
        self.assertEqual(diagnostics["M+ LaLiga 2"]["status"], "mapped_but_empty")
        self.assertEqual(diagnostics["M+ LaLiga 2"]["xmltv_entries"], 1)
        self.assertEqual(diagnostics["M+ LaLiga 2"]["xmltv_placeholder_entries"], 1)
        self.assertEqual(diagnostics["M+ LaLiga 5"]["status"], "no_source_mapping")

    def test_filters_upcoming_match_channel_placeholder(self):
        node = ET.fromstring(
            '<programme channel="mligs" start="20261230040000 +0000" stop="20261230080000 +0000">'
            '<title>Próximo partido - LALIGA TV HYPERMOTION</title></programme>'
        )
        self.assertTrue(is_placeholder_title("Próximo partido - LALIGA TV HYPERMOTION", "M+ LaLiga HyperMotion 1"))
        self.assertIsNone(parse_programme(node, "LALIGA TV HYPERMOTION", 0, 9999999999999))

    def test_filters_channel_name_placeholder(self):
        node = ET.fromstring(
            '<programme channel="mligs" start="20261229040000 +0000" stop="20261229080000 +0000">'
            '<title>LALIGA TV HYPERMOTION</title></programme>'
        )
        self.assertIsNone(parse_programme(node, "LALIGA TV HYPERMOTION", 0, 9999999999999))

    def test_filters_dazn_promo_placeholder(self):
        node = ET.fromstring(
            '<programme channel="m1sd" start="20261229040000 +0000" stop="20261229080000 +0000">'
            '<title>Disfruta de DAZN en Movistar Plus</title></programme>'
        )
        self.assertIsNone(parse_programme(node, "DAZN 1", 0, 9999999999999))

    def test_keeps_real_sports_event(self):
        node = ET.fromstring(
            '<programme channel="daznli" start="20261229040000 +0000" stop="20261229060000 +0000">'
            '<title>Premier League: Arsenal - Chelsea</title><desc>Partido de fútbol</desc>'
            '<category>Deportes</category></programme>'
        )
        parsed = parse_programme(node, "DAZN LALIGA", 0, 9999999999999)
        self.assertEqual(parsed["title"], "Premier League: Arsenal - Chelsea")
        self.assertEqual(parsed["description"], "Partido de fútbol")
        self.assertEqual(parsed["genre"], "Deportes")


    def test_merge_discards_non_finite_boolean_and_malformed_rows(self):
        existing = [
            {"start": 10, "end": 20, "title": "Keep"},
            {"start": True, "end": 30, "title": "Boolean"},
            {"start": float("nan"), "end": 40, "title": "NaN"},
            {"start": 50, "end": 60, "title": None},
            None,
        ]
        incoming = [
            {"start": 20, "end": 30, "title": "Next"},
            {"start": 30, "end": float("inf"), "title": "Infinite"},
            {"start": 40, "end": 50, "title": 123},
            {"start": 10**1000, "end": 10**1001, "title": "Huge"},
        ]
        merged, added = merge_programmes(existing, incoming)
        self.assertEqual(added, 1)
        self.assertEqual([item["title"] for item in merged], ["Keep", "Next"])

    def test_merge_deduplicates_normalized_titles_and_keeps_adjacent_events(self):
        existing = [{"start": 100, "end": 200, "title": "  Partido  "}]
        incoming = [
            {"start": 100, "end": 200, "title": "partido"},
            {"start": 200, "end": 300, "title": "Siguiente"},
        ]
        merged, added = merge_programmes(existing, incoming)
        self.assertEqual(added, 1)
        self.assertEqual([item["title"] for item in merged], ["  Partido  ", "Siguiente"])

    def test_existing_schedule_wins_on_overlap(self):
        old = [{"start": 100, "end": 200, "title": "Original"}]
        incoming = [{"start": 150, "end": 250, "title": "New"}]
        merged, added = merge_programmes(old, incoming)
        self.assertEqual(added, 0)
        self.assertEqual(merged[0]["title"], "Original")

    def test_official_channel_landing_pages_are_explicitly_mapped(self):
        self.assertEqual(LANDING_CHANNEL_MAP["mliga"], (13, "m-plus-laliga-tv", "M+ LALIGA"))
        self.assertEqual(LANDING_CHANNEL_MAP["mlig1"], (14, "m-plus-fanzone", "M+ LALIGA 2"))
        self.assertEqual(LANDING_CHANNEL_MAP["mlig3"], (16, "m-plus-laliga-tv-4", "M+ LALIGA 4"))
        self.assertEqual(LANDING_CHANNEL_MAP["mligs"], (19, "laliga-tv-hypermotion", "LALIGA TV HYPERMOTION"))
        self.assertEqual(LANDING_CHANNEL_MAP["mligs2"], (20, "laliga-tv-hypermotion-2", "LALIGA TV HYPERMOTION 2"))
        self.assertEqual(LANDING_CHANNEL_MAP["mligs3"], (21, "laliga-tv-hypermotion-3", "LALIGA TV HYPERMOTION 3"))
        self.assertEqual(LANDING_CHANNEL_MAP["daznli"], (24, "dazn-laliga", "DAZN LALIGA"))
        self.assertEqual(LANDING_CHANNEL_MAP["daznl2"], (25, "dazn-laliga-2", "DAZN LALIGA 2"))
        self.assertEqual(LANDING_CHANNEL_MAP["chapio"], (29, "m-plus-liga-de-campeones", "M+ Liga de Campeones"))
        self.assertEqual(LANDING_CHANNEL_MAP["chap1"], (30, "m-liga-de-campeones-1", "M+ Liga de Campeones 2"))
        self.assertEqual(LANDING_CHANNEL_MAP["m1sd"], (42, "dazn-1", "DAZN 1"))

    def test_landing_page_parser_extracts_live_slot_without_fabricated_start(self):
        html = """
        <title>Ver LALIGA TV HYPERMOTION 2 en Movistar Plus</title>
        <h1>LALIGA TV HYPERMOTION 2</h1>
        <h2>Hoy en LALIGA TV HYPERMOTION 2</h2>
        <div><span>17:00</span><a>LALIGA TV HYPERMOTION 2</a></div>
        <div><span>Ahora en emisión</span><a>Partido en directo sin hora exacta</a></div>
        <h2>Si te gusta</h2><p>Más contenidos</p>
        """
        observed = int(datetime(2026, 12, 30, 18, 0).replace(tzinfo=timezone.utc).timestamp() * 1000)
        events, live = parse_channel_landing_page_data(
            html, date(2026, 12, 30), "LALIGA TV HYPERMOTION 2",
            0, 9999999999999, observed,
        )
        self.assertEqual(len(events), 0)
        self.assertEqual(live["title"], "Partido en directo sin hora exacta")
        self.assertEqual(live["observed_at"], observed)
        self.assertEqual(live["valid_until"], observed + LIVE_MAX_AGE_MS)

    def test_live_marker_does_not_promote_following_channel_placeholders(self):
        cases = [
            ("M+ LALIGA 2", "M+ LALIGA 2 12:00 M+ LALIGA 2 00:00 M+ LALIGA 2"),
            ("M+ Liga de Campeones 2", "M+ Liga de Campeones 2 12:00 M+ Liga de Campeones 2 00:00 M+ Liga de Campeones 2"),
        ]
        for channel_name, _bad_combined_title in cases:
            html = f"""
            <title>Ver {channel_name} en Movistar Plus</title>
            <h1>{channel_name}</h1>
            <h2>Hoy en {channel_name}</h2>
            <div><span>Ahora en emisión</span><a>{channel_name}</a></div>
            <div><span>12:00</span><a>{channel_name}</a></div>
            <div><span>00:00</span><a>{channel_name}</a></div>
            <h2>Si te gusta</h2>
            """
            _, live = parse_channel_landing_page_data(
                html, date(2026, 12, 30), channel_name, 0, 9999999999999,
                1798650000000,
            )
            self.assertIsNone(live, f"El marcador del canal {channel_name} no es un título de programa")

    def test_live_slot_gets_overtime_grace_after_next_scheduled_start(self):
        html = """
        <title>Ver M+ LALIGA 2 en Movistar Plus</title>
        <h1>M+ LALIGA 2</h1>
        <h2>Hoy en M+ LALIGA 2</h2>
        <div><span>10:00</span><a>Programa anterior</a></div>
        <div><span>12:00</span><a>Próximo programa</a></div>
        <div><span>Ahora en emisión</span><a>Partido de fútbol</a></div>
        <h2>Si te gusta</h2>
        """
        observed = int(datetime(2026, 12, 30, 10, 30, tzinfo=timezone.utc).timestamp() * 1000)
        _, live = parse_channel_landing_page_data(
            html, date(2026, 12, 30), "M+ LALIGA 2", 0, 9999999999999,
            observed,
        )
        expected = int(datetime(2026, 12, 30, 11, 30, tzinfo=timezone.utc).timestamp() * 1000)
        self.assertEqual(live["title"], "Partido de fútbol")
        self.assertEqual(live["valid_until"], expected)

    def test_landing_page_without_live_marker_has_no_live_override(self):
        html = """
        <title>Ver M+ LALIGA 2 en Movistar Plus</title>
        <h1>M+ LALIGA 2</h1>
        <h2>Hoy en M+ LALIGA 2</h2>
        <div><span>23:00</span><a>Partido de fútbol</a></div>
        <h2>Si te gusta</h2>
        """
        _, live = parse_channel_landing_page_data(
            html, date(2026, 12, 30), "M+ LALIGA 2", 0, 9999999999999,
            1798650000000,
        )
        self.assertIsNone(live)

    def test_landing_page_parser_extracts_only_timed_programmes(self):
        html = """
        <title>Ver LALIGA TV HYPERMOTION 2 en Movistar Plus</title>
        <h1>LALIGA TV HYPERMOTION 2</h1>
        <h2>Hoy en LALIGA TV HYPERMOTION 2</h2>
        <div><span>05:00</span><a>LALIGA TV HYPERMOTION 2</a></div>
        <div><span>09:00</span><a>Deportes Tiempo de revisión (T26/27): Episodio 16</a></div>
        <div><span>13:00</span><a>Deportes Torneo Internacional LaLiga FC Futures: Final</a></div>
        <div><span>17:00</span><a>Deportes LALIGA TV HYPERMOTION 2 Ver programación completa #m6aa8e0377f4788023f430188 { background-image: url(test) } Consulta la programación de todos los canales Ver Guía TV completa</a></div>
        <div><span>Ahora en emisión</span><a>Partido en directo sin hora exacta</a></div>
        <h2>Si te gusta</h2><p>Más contenidos</p>
        """
        events = parse_channel_landing_page(
            html, date(2026, 12, 30), "LALIGA TV HYPERMOTION 2", 0, 9999999999999
        )
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["title"], "Deportes Tiempo de revisión (T26/27): Episodio 16")
        self.assertEqual(events[1]["title"], "Deportes Torneo Internacional LaLiga FC Futures: Final")
        self.assertLess(events[0]["start"], events[0]["end"])

    def test_landing_page_parser_rejects_stale_dated_schedule(self):
        html = """
        <title>DAZN MotoGP. Canal DAZN MotoGP | Movistar Plus</title>
        <h1>DAZN MotoGP</h1>
        <h2>Domingo 09 de agosto</h2>
        <div><span>10:30</span><a>MotoGP - GP de Gran Bretaña: Carrera MotoGP</a></div>
        <h2>Si te gusta DAZN MotoGP</h2>
        """
        with self.assertRaisesRegex(ValueError, "fecha distinta"):
            parse_channel_landing_page(
                html, date(2026, 12, 30), "DAZN MotoGP", 0, 9999999999999
            )

    def test_landing_page_parser_filters_footer_from_channel_placeholder(self):
        html = """
        <title>Ver M+ LALIGA 2 en Movistar Plus</title><h1>M+ LALIGA 2</h1>
        <h2>Hoy en M+ LALIGA 2</h2>
        <div><span>23:00</span><a>M+ LALIGA 2 Ver programación completa Consulta la programación de todos los canales</a></div>
        <h2>Si te gusta</h2>
        """
        events = parse_channel_landing_page(
            html, date(2026, 12, 30), "M+ LALIGA 2", 0, 9999999999999
        )
        self.assertEqual(events, [])

    def test_landing_page_parser_handles_midnight_after_filler(self):
        html = """
        <title>Ver M+ LALIGA 2 en Movistar Plus</title>
        <h1>M+ LALIGA 2</h1>
        <h2>Hoy en M+ LALIGA 2</h2>
        <div><span>23:00</span><a>M+ LALIGA 2</a></div>
        <div><span>01:00</span><a>Deportes Partido de fútbol</a></div>
        <h2>Si te gusta</h2>
        """
        events = parse_channel_landing_page(
            html, date(2026, 12, 30), "M+ LALIGA 2", 0, 9999999999999
        )
        self.assertEqual(len(events), 1)
        expected = int(datetime(2026, 12, 31, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)
        self.assertEqual(events[0]["start"], expected)

    def test_parse_official_channel_landing_schedule(self):
        html = """
        <title>Ver LALIGA TV HYPERMOTION 2 en Movistar Plus</title>
        <h1>LALIGA TV HYPERMOTION 2</h1>
        <div id="ele-1"><ul><li class="title">Deportes LALIGA HYPERMOTION: Racing - Eibar</li><li class="time">21:00</li></ul></div>
        <div id="ele-2"><ul><li class="title">LALIGA TV HYPERMOTION 2</li><li class="time">23:00</li></ul></div>
        """
        day = date(2026, 12, 30)
        events = parse_movistar_page(html, day, "LALIGA TV HYPERMOTION 2", 0, 9999999999999)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["title"], "Deportes LALIGA HYPERMOTION: Racing - Eibar")

    def test_html_channel_slugs_are_explicitly_mapped(self):
        self.assertEqual(HTML_CHANNEL_MAP["mcopa"], 39)
        self.assertEqual(HTML_CHANNEL_MAP["mlig3"], 16)
        self.assertEqual(HTML_CHANNEL_MAP["mligs3"], 21)
        self.assertEqual(HTML_CHANNEL_NAMES["mlig3"], "M+ LALIGA 4")
        self.assertEqual(HTML_CHANNEL_NAMES["mligs3"], "LALIGA TV HYPERMOTION 3")
        self.assertEqual(HTML_CHANNEL_MAP["chap1"], 30)
        self.assertEqual(HTML_CHANNEL_MAP["chap3"], 32)
        self.assertEqual(HTML_CHANNEL_MAP["chap9"], 38)
        self.assertEqual(HTML_CHANNEL_MAP["dazn3"], 44)
        self.assertEqual(HTML_CHANNEL_MAP["dazn4"], 45)
        self.assertEqual(HTML_CHANNEL_NAMES["dazn3"], "DAZN 3")
        self.assertEqual(HTML_CHANNEL_NAMES["dazn4"], "DAZN 4")

    def test_parse_official_dazn_schedule_discards_promo_and_keeps_match(self):
        html = """
        <h1>Programación de DAZN 3 hoy</h1>
        <div id="ele-1"><ul><li class="title">Disfruta de DAZN en Movistar Plus</li><li class="time">18:30</li></ul></div>
        <div id="ele-2"><ul><li class="title">Premier League: Hull City - Liverpool</li><li class="time">20:20</li></ul></div>
        """
        day = date(2026, 12, 30)
        events = parse_movistar_page(html, day, "DAZN 3", 0, 9999999999999)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["title"], "Premier League: Hull City - Liverpool")

    def test_parse_official_primera_federacion_page(self):
        html = """
        <h1>Programación de Primera Federación hoy</h1>
        <div id="ele-1"><ul><li class="title">Primera Federación (T26/27): Hércules - Murcia</li><li class="time">13:05</li></ul></div>
        <div id="ele-2"><ul><li class="title">Primera Federación (T26/27): Real Unión - Coria</li><li class="time">15:25</li></ul></div>
        """
        day = date(2026, 12, 30)
        events = parse_movistar_page(html, day, "Primera Federación", 0, 9999999999999)
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["title"], "Primera Federación (T26/27): Hércules - Murcia")
        self.assertLess(events[0]["start"], events[0]["end"])

    def test_parse_dazn_motogp_page_discards_channel_filler(self):
        html = """
        <h1>Programación de DAZN MotoGP hoy</h1>
        <div id="ele-1"><ul><li class="title">DAZN MotoGP</li><li class="time">09:00</li></ul></div>
        <div id="ele-2"><ul><li class="title">MotoGP - GP de Portugal: Carrera MotoGP</li><li class="time">13:00</li></ul></div>
        <div id="ele-3"><ul><li class="title">DAZN MotoGP</li><li class="time">14:30</li></ul></div>
        """
        day = date(2026, 12, 30)
        events = parse_movistar_page(html, day, "DAZN MotoGP", 0, 9999999999999)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["title"], "MotoGP - GP de Portugal: Carrera MotoGP")

    def test_rejects_html_page_for_a_different_channel(self):
        html = """
        <h1>Programación de La 1 hoy</h1>
        <div id="ele-1"><ul><li class="title">Noticias 24H</li><li class="time">09:00</li></ul></div>
        """
        with self.assertRaises(ValueError):
            parse_movistar_page(html, date(2026, 12, 30), "DAZN MotoGP", 0, 9999999999999)


    def test_augment_marks_html_failures_as_degraded_without_discarding_xmltv(self):
        now = datetime.now(timezone.utc)
        start = (now - timedelta(minutes=10)).strftime("%Y%m%d%H%M%S +0000")
        end = (now + timedelta(minutes=50)).strftime("%Y%m%d%H%M%S +0000")
        payload = f"""<tv>
          <channel id="mliga"><display-name>M+ LALIGA</display-name></channel>
          <programme channel="mliga" start="{start}" stop="{end}">
            <title>Partido real de prueba</title>
          </programme>
        </tv>""".encode("utf-8")
        catalog = [{"name": f"Canal {index}", "aliases": []} for index in range(50)]
        catalog[13] = {"name": "M+ LaLiga 1", "aliases": []}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "dist").mkdir()
            (root / "channels.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "dist" / "guide.json").write_text(
                json.dumps({"channels": [], "matched": [], "health": []}), encoding="utf-8"
            )
            with patch(
                "scripts.movistarplus_epg.collect_html_channels",
                return_value=({}, {"dazn3:2026-12-31": "HTTP 502"}),
            ), patch(
                "scripts.movistarplus_epg.collect_channel_landing_pages",
                return_value=({}, {}, {}),
            ):
                stats = augment(root, payload=payload)
            guide = json.loads((root / "dist" / "guide.json").read_text(encoding="utf-8"))
        health = next(item for item in guide["health"] if item["name"] == "Movistar Plus EPG")
        self.assertTrue(health["ok"])
        self.assertTrue(health["request_ok"])
        self.assertTrue(health["degraded"])
        self.assertEqual(health["html_errors"], 1)
        self.assertIn("dazn3:2026-12-31: HTTP 502", health["html_error_samples"][0])
        self.assertTrue(stats["degraded"])
        self.assertEqual(guide["channels"][0]["shows"][0]["title"], "Partido real de prueba")


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from scripts import update_alternative_broadcasts as alt


DAZN1_HTML = """
<html><body>
  <h3>Saturday, 3 January</h3>
  <div class="match">
    <span class="time">6:30</span>
    <a class="match" href="/match/inter-sassuolo">Internazionale vs Sassuolo</a>
    <a class="competition" href="/serie-a">Serie A</a>
  </div>
  <div class="match">
    <span class="time">14:45</span>
    <a class="match" href="/match/lens-psg">Lens vs PSG</a>
    <a class="competition" href="/ligue-1">Ligue 1</a>
  </div>
  <h3>Sunday, 4 January</h3>
  <div class="match replay">
    <span class="time">9:51</span>
    <a class="match" href="/match/replay">Repeat: Lens vs PSG</a>
    <a class="competition" href="/ligue-1">Ligue 1</a>
  </div>
</body></html>
"""

DAZN2_HTML = """
<html><body>
  <h3>Saturday, 3 January</h3>
  <div class="match">
    <span class="time">12:30</span>
    <a class="match" href="/match/roma-frosinone">Roma vs Frosinone</a>
    <a class="competition" href="/serie-a">Serie A</a>
  </div>
</body></html>
"""

MOVISTAR_HTML = """
<html><body>
  <section>
    <h2>Fútbol · Serie A</h2>
    <a href="/programa/1">Jornada 17: Monza - Milan</a>
    <a href="/programa/2">Jornada 17: Inter - Sassuolo</a>
  </section>
  <section>
    <h2>Fútbol · Bundesliga</h2>
    <a href="/programa/3">Jornada 15: Borussia Mönchengladbach- Bayern Múnich</a>
  </section>
</body></html>
"""


MOVISTAR_FUTURE_HTML = """
<html><body>
  <section>
    <h2>Fútbol · Serie A</h2>
    <article><a href="/programa/4">Jornada 18: Juventus - Torino</a><span>mié 6 - 12:20h</span></article>
    <article><a href="/programa/5">Jornada 18: Atalanta - Como</a><span>mié 6 - 17:50h</span></article>
    <article><a href="/programa/6">Jornada 19: Inter - Juventus</a><span>10 ene - 20:35h</span></article>
  </section>
  <section>
    <h2>Fútbol · Bundesliga</h2>
    <article><a href="/programa/7">Jornada 15: Borussia Mönchengladbach- Bayern Múnich</a><span>vie 9 - 18:20h</span></article>
    <article><a href="/programa/8">Jornada 16: Colonia- Borussia Dortmund</a><span>12 ene - 20:20h</span></article>
  </section>
  <section>
    <h2>Fútbol · Ligue 1</h2>
    <article><a href="/programa/9">Jornada 15: Lens - PSG</a><span>dom 3 - 20:35h</span></article>
  </section>
  <section>
    <h2>Baloncesto · Liga Endesa</h2>
    <article><a href="/programa/10">Jornada 16: Real Madrid - Valencia Basket</a><span>dom 3 - 18:00h</span></article>
  </section>
  <section>
    <h2>Horarios de rugby</h2>
    <article><a href="/programa/11">Jornada 9: Majadahonda - San Cugat</a><span>9 ene - 15:00h</span></article>
  </section>
  <section>
    <h2>Eurocup</h2>
    <article><a href="/programa/12">Jornada 13: Cluj - La Laguna Tenerife</a><span>mar 5 - 17:55h</span></article>
  </section>
</body></html>
"""


MOVISTAR_ADJACENT_HTML = """
<html><body>
  <section>
    <h2>Fútbol · Serie A</h2>
    <div class="fixture"><a href="/programa/10">Jornada 18: Juventus - Torino</a></div>
    <div class="meta">mié 6 - 12:20h</div>
    <div class="fixture"><a href="/programa/11">Jornada 18: Atalanta - Como</a></div>
    <div class="meta">mié 6 - 17:50h</div>
  </section>
  <section>
    <h2>Fútbol · Premier League</h2>
    <div class="fixture"><a href="/programa/12">Jornada 19: Brighton - Manchester United</a></div>
    <div class="meta">dom 3 - 13:20h</div>
  </section>
</body></html>
"""


TVEPG_DAZN2_HTML = """
<html><body>
  <h5>Hoy - 2/1/27 - Sábado</h5>
  <a href="/es/espana/c/dazn-2/fixture-1">12:00 Serie A Calcio (T26/27): Roma - Frosinone</a>
  <a href="/es/espana/c/dazn-2/fixture-2">14:00 Serie A Calcio (T26/27): Monza - Milan</a>
  <h5>Mañana - 3/1/27 - Domingo</h5>
  <a href="/es/espana/c/dazn-2/fixture-3">20:33 Ligue 1 (T26/27): Mónaco-Niza</a>
</body></html>
"""


MOVISTAR_TEXT_SIBLING_HTML = """
<html><body>
  <section>
    <h2>Fútbol · Serie A</h2>
    <div><a href="/programa/20">Jornada 18: Juventus - Torino</a></div>
    mié 6 - 12:20h
    <div><a href="/programa/21">Jornada 18: Atalanta - Como</a></div>
    mié 6 - 17:50h
  </section>
  <section>
    <h2>Fútbol · Bundesliga</h2>
    <div><a href="/programa/22">Jornada 15: Borussia Mönchengladbach- Bayern Múnich</a></div>
    vie 9 - 18:20h
  </section>
</body></html>
"""


class AlternativeBroadcastSourceTests(unittest.TestCase):
    def setUp(self):
        self.now = int(datetime(2027, 1, 2, 12, 0, tzinfo=ZoneInfo("Europe/Madrid")).timestamp())

    def test_direct_script_execution_resolves_sibling_epg_import(self):
        script = Path(__file__).with_name("update_alternative_broadcasts.py")
        completed = subprocess.run(
            [sys.executable, str(script), "--help"],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("--site", completed.stdout)
        self.assertIn("--state", completed.stdout)

    # Regression coverage mirrors TVEpg’s live Spanish date headings and compact scoreline labels.
    def test_tvepg_extracts_channel_number_from_daily_dazn_schedule(self):
        rows = alt.extract_tvepg_channel_schedule(
            TVEPG_DAZN2_HTML, "DAZN 2",
            datetime.fromtimestamp(self.now, alt.MADRID),
        )
        self.assertEqual(len(rows), 3)
        roma = next(row for row in rows if row["home"] == "Roma")
        self.assertEqual(roma["away"], "Frosinone")
        self.assertEqual(roma["date"], "2027-01-02")
        self.assertEqual(roma["channel"], "DAZN 2")
        self.assertEqual(roma["source"], "TVEpg.eu")
        monaco = next(row for row in rows if row["home"] == "Mónaco")
        self.assertEqual(monaco["away"], "Niza")
        self.assertEqual(monaco["date"], "2027-01-03")
        self.assertEqual(monaco["league"], "Ligue 1")

    def test_tvepg_channel_rows_merge_into_the_exact_fixture_not_other_matches(self):
        base = [
            {"league": "Serie A", "date": "2027-01-02", "home": "Roma",
             "away": "Frosinone", "timestamp": self.now + 6 * 3600,
             "channels": [], "services": ["DAZN"]},
            {"league": "Serie A", "date": "2027-01-02", "home": "Monza",
             "away": "AC Milan", "timestamp": self.now + 10 * 3600,
             "channels": [], "services": ["DAZN"]},
        ]
        rows = alt.extract_tvepg_channel_schedule(
            TVEPG_DAZN2_HTML, "DAZN 2",
            datetime.fromtimestamp(self.now, alt.MADRID),
        )
        stats = alt.merge_enrichments(base, rows, [])
        self.assertEqual(stats["dazn_linear_matches"], 2)
        self.assertEqual(base[0]["channels"], ["DAZN 2"])
        self.assertEqual(base[1]["channels"], ["DAZN 2"])
        self.assertIn("TVEpg.eu", base[0]["sources"])
        assignments = {(row["home"], row["away"], row["channel"], row["source"])
                       for row in stats["channel_assignments"]}
        self.assertIn(("Roma", "Frosinone", "DAZN 2", "TVEpg.eu"), assignments)
        self.assertIn(("Monza", "AC Milan", "DAZN 2", "TVEpg.eu"), assignments)

    def test_extracts_exact_dazn1_channel_rows_and_skips_replays(self):
        rows = alt.extract_channel_schedule(
            DAZN1_HTML, "DAZN 1", datetime.fromtimestamp(self.now, alt.MADRID)
        )
        self.assertEqual(len(rows), 2)
        by_home = {row["home"]: row for row in rows}
        self.assertEqual(by_home["Internazionale"]["away"], "Sassuolo")
        self.assertEqual(by_home["Internazionale"]["date"], "2027-01-03")
        self.assertEqual(by_home["Lens"]["channel"], "DAZN 1")
        self.assertNotIn("Repeat", [row["home"] for row in rows])

    def test_extracts_dazn2_rows_separately_from_dazn1(self):
        rows = alt.extract_channel_schedule(
            DAZN2_HTML, "DAZN 2", datetime.fromtimestamp(self.now, alt.MADRID)
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["channel"], "DAZN 2")
        self.assertEqual(rows[0]["home"], "Roma")
        self.assertEqual(rows[0]["date"], "2027-01-03")

    def test_movistar_agenda_extracts_only_named_matches(self):
        rows = alt.extract_movistar_matches(MOVISTAR_HTML)
        self.assertEqual(len(rows), 3)
        self.assertTrue(any(row["home"] == "Monza" and row["away"] == "Milan" for row in rows))
        self.assertTrue(any("Mönchengladbach" in row["home"] for row in rows))

    def test_cologne_and_colonia_names_normalize_to_the_same_team(self):
        official_name = alt.normalize_team("1. FC Köln")
        self.assertEqual(alt.normalize_team("Colonia"), official_name)
        self.assertEqual(alt.normalize_team("Cologne"), official_name)

    def test_movistar_agenda_extracts_competition_and_future_calendar_date(self):
        rows = alt.extract_movistar_matches(
            MOVISTAR_FUTURE_HTML,
            datetime.fromtimestamp(self.now, alt.MADRID),
        )
        self.assertEqual(len(rows), 6)
        self.assertFalse(any("Valencia Basket" in row["away"] for row in rows))
        self.assertFalse(any("Majadahonda" in row["home"] for row in rows))
        self.assertFalse(any("Cluj" in row["home"] for row in rows))
        by_home = {row["home"]: row for row in rows}
        self.assertEqual(by_home["Juventus"]["league"], "Serie A")
        self.assertEqual(by_home["Juventus"]["date"], "2027-01-06")
        self.assertEqual(by_home["Juventus"]["program_time"], "12:20")
        self.assertEqual(by_home["Inter"]["date"], "2027-01-10")
        self.assertEqual(by_home["Borussia Mönchengladbach"]["league"], "Bundesliga")
        self.assertEqual(by_home["Borussia Mönchengladbach"]["date"], "2027-01-09")
        self.assertEqual(by_home["Lens"]["league"], "Ligue 1")
        self.assertEqual(by_home["Lens"]["date"], "2027-01-03")

    def test_movistar_bare_text_siblings_supply_date_and_time(self):
        rows = alt.extract_movistar_matches(
            MOVISTAR_TEXT_SIBLING_HTML,
            datetime.fromtimestamp(self.now, alt.MADRID),
        )
        self.assertEqual(len(rows), 3)
        by_home = {row["home"]: row for row in rows}
        self.assertEqual(by_home["Juventus"]["date"], "2027-01-06")
        self.assertEqual(by_home["Juventus"]["program_time"], "12:20")
        self.assertEqual(by_home["Atalanta"]["date"], "2027-01-06")
        self.assertEqual(by_home["Borussia Mönchengladbach"]["date"], "2027-01-09")

    def test_movistar_adjacent_metadata_is_parsed_and_other_leagues_are_excluded(self):
        rows = alt.extract_movistar_matches(
            MOVISTAR_ADJACENT_HTML,
            datetime.fromtimestamp(self.now, alt.MADRID),
        )
        self.assertEqual(len(rows), 2)
        by_home = {row["home"]: row for row in rows}
        self.assertEqual(by_home["Juventus"]["date"], "2027-01-06")
        self.assertEqual(by_home["Juventus"]["program_time"], "12:20")
        self.assertEqual(by_home["Atalanta"]["date"], "2027-01-06")
        self.assertEqual(by_home["Atalanta"]["program_time"], "17:50")
        self.assertNotIn("Brighton", by_home)

    def test_movistar_adds_future_calendar_rows_without_inventing_kickoff(self):
        base = [
            {"league": "Serie A", "date": "2027-01-03", "home": "Inter Milan",
             "away": "Sassuolo", "timestamp": self.now + 12 * 3600,
             "channels": [], "services": []},
        ]
        rows = alt.extract_movistar_matches(
            MOVISTAR_FUTURE_HTML,
            datetime.fromtimestamp(self.now, alt.MADRID),
        )
        stats = alt.merge_enrichments(base, [], rows)
        juventus = next(row for row in base if row["home"] == "Juventus")
        gladbach = next(row for row in base if row["home"] == "Borussia Mönchengladbach")
        self.assertEqual(stats["movistar_calendar_fixtures"], 6)
        self.assertEqual(juventus["date"], "2027-01-06")
        self.assertNotIn("timestamp", juventus)
        self.assertEqual(juventus["program_time"], "12:20")
        self.assertIn("Movistar Plus+", juventus["services"])
        self.assertNotIn("timestamp", gladbach)

    def test_merge_adds_channel_and_platform_only_to_exact_fixtures(self):
        base = [
            {"league": "Serie A", "date": "2027-01-03", "home": "Inter Milan",
             "away": "Sassuolo", "timestamp": self.now + 12 * 3600,
             "channels": [], "services": ["DAZN"]},
            {"league": "Serie A", "date": "2027-01-03", "home": "Roma",
             "away": "Frosinone", "timestamp": self.now + 14 * 3600,
             "channels": [], "services": ["DAZN"]},
            {"league": "Bundesliga", "date": "2027-01-09", "home": "Borussia Mönchengladbach",
             "away": "Bayern Munich", "timestamp": self.now + 7 * 86400,
             "channels": [], "services": ["DAZN"]},
        ]
        channels = [
            {"home": "Internazionale", "away": "Sassuolo", "date": "2027-01-03",
             "channel": "DAZN 1", "source_url": alt.CHANNEL_PAGES["DAZN 1"]},
            {"home": "Roma", "away": "Frosinone", "date": "2027-01-03",
             "channel": "DAZN 2", "source_url": alt.CHANNEL_PAGES["DAZN 2"]},
        ]
        movistar = [
            {"home": "Inter", "away": "Sassuolo", "source_url": alt.MOVISTAR_URL},
            {"home": "Borussia Mönchengladbach", "away": "Bayern Múnich",
             "source_url": alt.MOVISTAR_URL},
        ]
        stats = alt.merge_enrichments(base, channels, movistar)
        self.assertEqual(stats["dazn_linear_matches"], 2)
        self.assertEqual(stats["movistar_app_matches"], 2)
        self.assertEqual(base[0]["channels"], ["DAZN 1"])
        self.assertIn("Movistar Plus+", base[0]["services"])
        self.assertEqual(base[1]["channels"], ["DAZN 2"])
        self.assertEqual(base[2]["channels"], [])
        self.assertIn("Movistar Plus+", base[2]["services"])

    def test_dazn_channel_is_merged_into_future_movistar_only_fixture(self):
        base = []
        channels = [
            {"home": "Juventus", "away": "Torino", "date": "2027-01-06",
             "channel": "DAZN 3", "source_url": alt.CHANNEL_PAGES["DAZN 3"]},
        ]
        movistar = [
            {"league": "Serie A", "date": "2027-01-06", "home": "Juventus",
             "away": "Torino", "program_time": "12:20", "source_url": alt.MOVISTAR_URL},
        ]
        stats = alt.merge_enrichments(base, channels, movistar)
        self.assertEqual(len(base), 1)
        self.assertEqual(base[0]["channels"], ["DAZN 3"])
        self.assertIn("Movistar Plus+", base[0]["services"])
        self.assertIn("Live Soccer TV", base[0]["sources"])
        self.assertEqual(stats["dazn_linear_matches"], 1)
        self.assertEqual(stats["movistar_calendar_fixtures"], 1)

    def test_ambiguous_repeat_fixture_is_not_assigned(self):
        fixtures = [
            {"home": "Inter", "away": "Sassuolo", "date": "2027-01-03"},
            {"home": "Internazionale", "away": "Sassuolo", "date": "2027-01-10"},
        ]
        self.assertIsNone(alt._find_target(fixtures, "Inter Milan", "Sassuolo"))

    def test_update_persists_enrichments_and_keeps_base_when_sources_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "dist"
            state_path = root / ".cache" / "alternative.json"
            site.mkdir()
            base_fixture = {
                "league": "Serie A", "date": "2027-01-03",
                "home": "Inter Milan", "away": "Sassuolo",
                "timestamp": self.now + 12 * 3600,
                "channels": [], "services": ["DAZN"],
            }
            base_fixture_tvepg = {
                "league": "Serie A", "date": "2027-01-02",
                "home": "Roma", "away": "Frosinone",
                "timestamp": self.now + 6 * 3600,
                "channels": [], "services": ["DAZN"],
            }
            public_path = site / "external-broadcasts.json"
            public_path.write_text(json.dumps({
                "provider": "FutbolenlaTV",
                "fixtures": [base_fixture, base_fixture_tvepg]
            }), encoding="utf-8")
            pages = {
                alt.CHANNEL_PAGES["DAZN 1"]: DAZN1_HTML,
                alt.CHANNEL_PAGES["DAZN 2"]: DAZN2_HTML,
                alt.CHANNEL_PAGES["DAZN 3"]: "<html></html>",
                alt.CHANNEL_PAGES["DAZN 4"]: "<html></html>",
                alt.TVEPG_CHANNEL_PAGES["DAZN 1"]: "<html></html>",
                alt.TVEPG_CHANNEL_PAGES["DAZN 2"]: TVEPG_DAZN2_HTML,
                alt.TVEPG_CHANNEL_PAGES["DAZN 3"]: "<html></html>",
                alt.TVEPG_CHANNEL_PAGES["DAZN 4"]: "<html></html>",
                alt.MOVISTAR_URL: MOVISTAR_HTML,
            }
            with patch.object(alt, "fetch_page", side_effect=lambda url: pages[url]):
                result = alt.update(site, state_path, now=self.now, max_age=0)
            published = json.loads(public_path.read_text(encoding="utf-8"))
            saved = published["fixtures"][0]
            self.assertEqual(saved["channels"], ["DAZN 1"])
            self.assertIn("Movistar Plus+", saved["services"])
            self.assertIn("Live Soccer TV", saved["sources"])
            self.assertEqual(result["dazn_linear_matches"], 2)
            self.assertEqual(result["movistar_app_matches"], 1)
            tvepg_fixture = next(
                item for item in published["fixtures"] if item["home"] == "Roma"
            )
            self.assertEqual(tvepg_fixture["channels"], ["DAZN 2"])
            self.assertIn("TVEpg.eu", tvepg_fixture["sources"])

            # A subsequent total provider outage must not remove last known
            # broadcast data from the published JSON.
            with patch.object(alt, "fetch_page", side_effect=OSError("temporary outage")):
                failed = alt.update(site, state_path, now=self.now + 7200, max_age=0)
            preserved = json.loads(public_path.read_text(encoding="utf-8"))
            self.assertEqual(preserved["fixtures"][0]["channels"], ["DAZN 1"])
            self.assertEqual(preserved["fixtures"][0]["services"], ["DAZN", "Movistar Plus+"])
            self.assertEqual(len(failed["source_errors"]), 9)


if __name__ == "__main__":
    unittest.main()

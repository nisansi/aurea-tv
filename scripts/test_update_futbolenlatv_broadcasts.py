from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from unittest.mock import patch

from scripts.update_futbolenlatv_broadcasts import fetch_page, find_broadcast, update


SERIE_A_HTML = """
<html><body>
<h3>Sábado, 02/01/2027</h3>
<div class="event">
  <span class="time">20:45</span>
  <a class="competition">Serie A Italiana</a>
  <a class="home">Monza</a>
  <a class="away">AC Milan</a>
  <a class="channel">DAZN (Ver en directo)</a>
  <a class="channel">M+ Vamos (11 y 50)</a>
  <a class="channel">M+ #Vamos Bar (307)</a>
</div>
<div class="event">
  <span class="time">12:30</span>
  <a class="competition">Serie A Italiana</a>
  <a class="home">Inter Milan</a>
  <a class="away">Sassuolo</a>
  <a class="channel">DAZN (Ver en directo)</a>
  <a class="channel">Movistar Plus+ (M8): VER PARTIDO</a>
  <a class="channel">Orange Fútbol 3 (109)</a>
</div>
</body></html>
"""

LIGUE1_HTML = """
<html><body>
<h3>Sábado, 02/01/2027</h3>
<div class="event">
  <span class="time">20:45</span>
  <a class="competition">Francia Ligue 1</a>
  <a class="home">AS Monaco</a>
  <a class="away">Nice</a>
  <a class="channel">DAZN (Ver en directo)</a>
  <a class="channel">TV5MONDE</a>
</div>
</body></html>
"""

BUNDESLIGA_HTML = """
<html><body>
<h3>Viernes, 08/01/2027</h3>
<div class="event">
  <span class="time">18:30</span>
  <a class="competition">Bundesliga</a>
  <a class="home">Borussia M'gladbach</a>
  <a class="away">FC Bayern</a>
  <a class="channel">DAZN (Ver en directo)</a>
</div>
</body></html>
"""


class FutbolenlaTVBroadcastTests(unittest.TestCase):
    def test_extracts_streaming_service_and_linear_channels_for_monza_milan(self):
        result = find_broadcast(SERIE_A_HTML, "Monza", "AC Milan")
        self.assertEqual(result["services"], ["DAZN"])
        self.assertEqual(
            result["channels"],
            ["M+ Vamos", "M+ #Vamos Bar"],
        )

    def test_extracts_movistar_plus_and_orange_channels_for_inter_sassuolo(self):
        result = find_broadcast(SERIE_A_HTML, "Internazionale", "Sassuolo")
        self.assertEqual(result["services"], ["DAZN"])
        self.assertEqual(
            result["channels"],
            ["Movistar Plus+", "Orange Fútbol 3"],
        )

    def test_extracts_tv5monde_for_ligue1(self):
        result = find_broadcast(LIGUE1_HTML, "AS Monaco", "OGC Nice")
        self.assertEqual(result["services"], ["DAZN"])
        self.assertEqual(result["channels"], ["TV5MONDE"])

    def test_matches_bundesliga_variants(self):
        result = find_broadcast(BUNDESLIGA_HTML, "Borussia Mönchengladbach", "Bayern Munich")
        self.assertEqual(result["services"], ["DAZN"])
        self.assertEqual(result["channels"], [])

    def test_does_not_match_an_unrelated_fixture(self):
        self.assertIsNone(find_broadcast(SERIE_A_HTML, "Roma", "Juventus"))

    def test_update_publishes_all_three_leagues_from_schedule_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "dist"
            state = root / ".cache" / "state.json"
            (site).mkdir()
            fixtures = [
                {
                    "fixture": {"id": 1, "timestamp": 1_800_000_000},
                    "league": {"id": 135, "name": "Serie A"},
                    "teams": {"home": {"name": "Monza"}, "away": {"name": "AC Milan"}},
                },
                {
                    "fixture": {"id": 2, "timestamp": 1_800_000_001},
                    "league": {"id": 61, "name": "Ligue 1"},
                    "teams": {"home": {"name": "AS Monaco"}, "away": {"name": "Nice"}},
                },
                {
                    "fixture": {"id": 3, "timestamp": 1_800_000_002},
                    "league": {"id": 78, "name": "Bundesliga"},
                    "teams": {"home": {"name": "Borussia Mönchengladbach"}, "away": {"name": "Bayern Munich"}},
                },
            ]
            (site / "external-fixtures.json").write_text(
                json.dumps({"fixtures": fixtures}), encoding="utf-8"
            )
            pages = {
                "https://www.futbolenlatv.es/competicion/calcio-serie-a": SERIE_A_HTML,
                "https://www.futbolenlatv.es/competicion/ligue-1": LIGUE1_HTML,
                "https://www.futbolenlatv.es/competicion/bundesliga": BUNDESLIGA_HTML,
            }
            with patch(
                "scripts.update_futbolenlatv_broadcasts.fetch_page",
                side_effect=lambda url: pages[url],
            ) as fetch:
                result = update(site, state, now=1_800_000_100)

            public = json.loads((site / "external-broadcasts.json").read_text(encoding="utf-8"))
            self.assertEqual(fetch.call_count, 3)
            self.assertEqual(result["matched"], 4)
            saved = json.loads(state.read_text(encoding="utf-8"))
            self.assertTrue(all(item.get("timestamp") for item in saved["fixtures"]))
            monza = next(item for item in saved["fixtures"] if item["home"] == "Monza")
            self.assertEqual(monza["date"], "2027-01-02")
            self.assertEqual(monza["time"], "20:45")
            self.assertEqual(monza["timestamp"], int(datetime(2027, 1, 2, 20, 45, tzinfo=ZoneInfo("Europe/Madrid")).timestamp()))
            inter = next(item for item in saved["fixtures"] if item["home"] == "Inter Milan")
            self.assertIsNone(inter.get("fixture_id"))
            self.assertEqual(
                {item["league"] for item in public["fixtures"]},
                {"Serie A", "Ligue 1", "Bundesliga"},
            )
            self.assertEqual(
                {item["home"] for item in public["fixtures"]},
                {"Monza", "Inter Milan", "AS Monaco", "Borussia M'gladbach"},
            )

    def test_duplicate_fixture_cards_merge_app_and_linear_channels(self):
        from scripts.update_futbolenlatv_broadcasts import extract_schedule
        html = """
        <html><body>
          <nav><a class="channel">M+ #Vamos Bar (307)</a></nav>
          <h3>Sábado, 02/01/2027</h3>
          <div class="event">
            <span class="time">20:45</span>
            <a class="competition">Serie A Italiana</a>
            <a class="home">Monza</a>
            <a class="away">AC Milan</a>
            <a class="channel">DAZN (Ver en directo)</a>
          </div>
          <div class="event">
            <span class="time">20:45</span>
            <a class="competition">Serie A Italiana</a>
            <a class="home">Monza</a>
            <a class="away">AC Milan</a>
            <a class="channel">DAZN (Ver en directo)</a>
            <a class="channel">M+ Vamos (11 y 50)</a>
            <a class="channel">M+ #Vamos Bar (307)</a>
          </div>
        </body></html>
        """
        rows = extract_schedule(html, "Serie A")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["services"], ["DAZN"])
        self.assertEqual(rows[0]["channels"], ["M+ Vamos", "M+ #Vamos Bar"])

    def test_extract_schedule_does_not_inherit_menu_channels_from_page_header(self):
        from scripts.update_futbolenlatv_broadcasts import extract_schedule
        html = """
        <html><body>
          <nav><a class="channel">M+ #Vamos Bar (307)</a></nav>
          <h3>Sábado, 02/01/2027</h3>
          <div class="event">
            <span class="time">20:45</span>
            <a class="competition">Serie A Italiana</a>
            <a class="home">Monza</a>
            <a class="away">AC Milan</a>
            <a class="channel">DAZN (Ver en directo)</a>
          </div>
        </body></html>
        """
        rows = extract_schedule(html, "Serie A")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["channels"], [])
        self.assertEqual(rows[0]["services"], ["DAZN"])

    def test_extract_schedule_discards_parent_container_duplicate_with_previous_date(self):
        from scripts.update_futbolenlatv_broadcasts import extract_schedule
        html = """
        <html><body>
          <h3>Viernes, 08/01/2027</h3>
          <div class="day-wrapper">
            <h3>Sábado, 09/01/2027</h3>
            <div class="event">
              <span class="time">15:30</span>
              <a class="competition">Bundesliga</a>
              <a class="home">Hoffenheim</a>
              <a class="away">SV Elversberg</a>
              <a class="channel">DAZN (Ver en directo)</a>
            </div>
          </div>
        </body></html>
        """
        rows = extract_schedule(html, "Bundesliga")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["date"], "2027-01-09")
        self.assertEqual(rows[0]["time"], "15:30")
        self.assertEqual(rows[0]["home"], "Hoffenheim")
        self.assertEqual(rows[0]["away"], "SV Elversberg")

    def test_extract_schedule_reads_date_time_and_channels_from_competition_html(self):
        from scripts.update_futbolenlatv_broadcasts import extract_schedule
        rows = extract_schedule(SERIE_A_HTML, "Serie A")
        monza = next(item for item in rows if item["home"] == "Monza")
        self.assertEqual(monza["date"], "2027-01-02")
        self.assertEqual(monza["time"], "20:45")
        self.assertEqual(monza["services"], ["DAZN"])
        self.assertEqual(monza["channels"], ["M+ Vamos", "M+ #Vamos Bar"])
        self.assertGreater(monza["timestamp"], 0)

    def test_extract_schedule_reads_date_time_and_channels_from_competition_html(self):
        from scripts.update_futbolenlatv_broadcasts import extract_schedule
        rows = extract_schedule(SERIE_A_HTML, "Serie A")
        monza = next(item for item in rows if item["home"] == "Monza")
        self.assertEqual(monza["date"], "2027-01-02")
        self.assertEqual(monza["time"], "20:45")
        self.assertEqual(monza["services"], ["DAZN"])
        self.assertEqual(monza["channels"], ["M+ Vamos", "M+ #Vamos Bar"])
        self.assertGreater(monza["timestamp"], 0)

    def test_legacy_cache_schema_forces_a_fresh_three_league_parse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "dist"
            state = root / ".cache" / "state.json"
            site.mkdir()
            state.parent.mkdir(parents=True)
            state.write_text(json.dumps({
                "schema_version": 5,
                "fetched_at": "2027-01-02T10:00:00+00:00",
                "fixtures": [{"league": "Serie A", "home": "Old", "away": "Row"}],
            }), encoding="utf-8")
            pages = {
                "https://www.futbolenlatv.es/competicion/calcio-serie-a": SERIE_A_HTML,
                "https://www.futbolenlatv.es/competicion/ligue-1": LIGUE1_HTML,
                "https://www.futbolenlatv.es/competicion/bundesliga": BUNDESLIGA_HTML,
            }
            with patch(
                "scripts.update_futbolenlatv_broadcasts.fetch_page",
                side_effect=lambda url: pages[url],
            ) as fetch:
                result = update(site, state, now=1_798_884_300)
            self.assertEqual(fetch.call_count, 3)
            self.assertNotIn("cache_skipped", result)
            self.assertEqual(result["source_fixture_counts"], {
                "Serie A": 2, "Ligue 1": 1, "Bundesliga": 1
            })
            refreshed = json.loads(state.read_text(encoding="utf-8"))
            self.assertEqual(refreshed["schema_version"], 7)
            self.assertNotIn("Old", [item["home"] for item in refreshed["fixtures"]])

    def test_fetch_page_retries_transient_network_errors(self):
        class FakeResponse:
            status = 200
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, limit):
                return b"<html>ok</html>"

        with patch(
            "scripts.update_futbolenlatv_broadcasts.urlopen",
            side_effect=[OSError("temporary network error"), FakeResponse()],
        ) as request, patch("scripts.update_futbolenlatv_broadcasts.time.sleep"):
            result = fetch_page("https://www.futbolenlatv.es/competicion/ligue-1")
        self.assertIn("ok", result)
        self.assertEqual(request.call_count, 2)

    def test_failed_league_source_preserves_its_last_good_fixture_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "dist"
            state_path = root / ".cache" / "state.json"
            site.mkdir()
            state_path.parent.mkdir(parents=True)
            now = int(datetime(2027, 1, 2, 18, 0, tzinfo=ZoneInfo("Europe/Madrid")).timestamp())
            old_ligue1 = {
                "league": "Ligue 1",
                "date": "2027-01-03",
                "time": "20:45",
                "timestamp": int(datetime(2027, 1, 3, 20, 45, tzinfo=ZoneInfo("Europe/Madrid")).timestamp()),
                "home": "Lens",
                "away": "PSG",
                "channels": [],
                "services": ["DAZN"],
                "source": "FutbolenlaTV",
            }
            state_path.write_text(json.dumps({
                "schema_version": 6,
                "fetched_at": "2027-01-02T00:00:00+00:00",
                "fixtures": [old_ligue1],
            }), encoding="utf-8")
            pages = {
                "https://www.futbolenlatv.es/competicion/calcio-serie-a": SERIE_A_HTML,
                "https://www.futbolenlatv.es/competicion/bundesliga": BUNDESLIGA_HTML,
            }
            def fetch(url):
                if url.endswith("/ligue-1"):
                    raise OSError("temporary source outage")
                return pages[url]

            with patch("scripts.update_futbolenlatv_broadcasts.fetch_page", side_effect=fetch):
                result = update(site, state_path, now=now)
            self.assertEqual(result["source_error_leagues"], ["Ligue 1"])
            self.assertEqual(result["source_fixture_counts"], {"Serie A": 2, "Bundesliga": 1})
            refreshed = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertTrue(any(
                item["league"] == "Ligue 1" and item["home"] == "Lens"
                for item in refreshed["fixtures"]
            ))
            public = json.loads((site / "external-broadcasts.json").read_text(encoding="utf-8"))
            self.assertTrue(any(
                item["league"] == "Ligue 1" and item["home"] == "Lens"
                for item in public["fixtures"]
            ))

    def test_recent_cache_skips_network_and_keeps_saved_broadcasts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "dist"
            state = root / ".cache" / "state.json"
            saved = {
                "schema_version": 7,
                "fetched_at": "2027-01-02T10:00:00+00:00",
                "fixtures": [{
                    "league": "Serie A",
                    "home": "Monza",
                    "away": "AC Milan",
                    "services": ["DAZN"],
                    "channels": ["M+ Vamos"],
                }],
            }
            state.parent.mkdir(parents=True)
            state.write_text(json.dumps(saved), encoding="utf-8")
            with patch("scripts.update_futbolenlatv_broadcasts.fetch_page") as fetch:
                result = update(site, state, now=1_798_884_300)
            self.assertEqual(result["cache_skipped"], 1)
            self.assertEqual(fetch.call_count, 0)
            public = json.loads((site / "external-broadcasts.json").read_text(encoding="utf-8"))
            self.assertEqual(public["fixtures"][0]["channels"], ["M+ Vamos"])


if __name__ == "__main__":
    unittest.main()

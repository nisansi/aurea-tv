import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from scripts.update_api_football_lineups import (
    _describe_api_errors, _fixture_dates, _recent_sync, clean_lineups, merge_details, refresh, update_state,
    write_public_league_fixtures,
)


class ApiFootballLineupsTests(unittest.TestCase):
    def sample_fixture(self, fixture_id=1001, ts=1_800_000_000):
        return {
            "fixture": {"id": fixture_id, "date": "2027-01-02T18:00:00+01:00", "timestamp": ts,
                        "status": {"short": "NS"}, "venue": {"name": "Stadium"}},
            "league": {"id": 39, "name": "Premier League", "season": 2026},
            "teams": {"home": {"id": 10, "name": "Home FC", "logo": "home.png"},
                      "away": {"id": 20, "name": "Away FC", "logo": "away.png"}},
        }

    def test_plan_error_diagnostic_redacts_the_api_key(self):
        secret = "A" * 40
        message = _describe_api_errors({"plan": f"Free plan restriction for {secret}"}, secret)
        self.assertIn("restricción del plan", message)
        self.assertNotIn(secret, message)
        self.assertIn("[clave oculta]", message)

    def test_fixture_dates_cover_utc_today_and_tomorrow(self):
        madrid = ZoneInfo("Europe/Madrid")
        now = int(datetime(2027, 1, 2, 4, 0, tzinfo=madrid).timestamp())
        self.assertEqual(_fixture_dates(now), ["2027-01-02", "2027-01-03"])
        after_midnight = int(datetime(2027, 1, 3, 0, 30, tzinfo=madrid).timestamp())
        self.assertEqual(_fixture_dates(after_midnight), ["2027-01-02", "2027-01-03"])

    def test_recent_sync_enforces_request_cooldown(self):
        now = int(datetime(2027, 1, 2, 4, 0, tzinfo=ZoneInfo("Europe/Madrid")).timestamp())
        state = {"last_successful_sync": datetime.fromtimestamp(now - 300, ZoneInfo("Europe/Madrid")).isoformat()}
        self.assertTrue(_recent_sync(state, now))
        self.assertFalse(_recent_sync(state, now - 60 * 60))

    def test_refresh_uses_date_filter_and_batches_fixture_details(self):
        madrid = ZoneInfo("Europe/Madrid")
        now = int(datetime(2027, 1, 2, 18, 0, tzinfo=madrid).timestamp())
        fixture = self.sample_fixture(1001, now + 2 * 3600)
        detailed = dict(fixture)
        detailed["lineups"] = [
            {"team": {"id": 10, "name": "Home FC", "logo": "home.png"}, "formation": "4-3-3",
             "startXI": [{"player": {"id": 7, "name": "Keeper", "number": 1, "pos": "G", "grid": "1:1"}}],
             "substitutes": []},
            {"team": {"id": 20, "name": "Away FC", "logo": "away.png"}, "formation": "4-4-2",
             "startXI": [{"player": {"id": 8, "name": "Forward", "number": 9, "pos": "F", "grid": "4:1"}}],
             "substitutes": []},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site, state_path = root / "dist", root / ".cache" / "state.json"
            with patch("scripts.update_api_football_lineups._api_get", side_effect=[
                {"response": [fixture]}, {"response": []}, {"response": [detailed]},
            ]) as api:
                result = refresh(site, state_path, "test-key", now)
            self.assertEqual(result["fixtures_checked"], 1)
            self.assertEqual(result["matches_updated"], 1)
            self.assertEqual(api.call_args_list[0].args[1], {"date": "2027-01-02"})
            self.assertEqual(api.call_args_list[1].args[1], {"date": "2027-01-03"})
            self.assertEqual(api.call_args_list[2].args[1], {"id": 1001})
            public = json.loads((site / "lineups.json").read_text(encoding="utf-8"))
            self.assertEqual(len(public["matches"][0]["lineups"]), 2)

    def test_public_external_fixture_feed_contains_only_the_three_new_leagues(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "dist"
            state = {
                "league_fixtures_updated_at": "2027-01-02T18:00:00+01:00",
                "league_fixtures": [
                    {"fixture": {"id": 1, "timestamp": 1_800_000_000},
                     "league": {"id": 135, "name": "Serie A"}},
                    {"fixture": {"id": 2, "timestamp": 1_800_000_001},
                     "league": {"id": 61, "name": "Ligue 1"}},
                    {"fixture": {"id": 3, "timestamp": 1_800_000_002},
                     "league": {"id": 78, "name": "Bundesliga"}},
                    {"fixture": {"id": 4, "timestamp": 1_800_000_003},
                     "league": {"id": 39, "name": "Premier League"}},
                ],
            }
            write_public_league_fixtures(site, state)
            public = json.loads((site / "external-fixtures.json").read_text(encoding="utf-8"))
            self.assertEqual(public["provider"], "API-Football")
            self.assertEqual(
                {item["league"]["id"] for item in public["fixtures"]},
                {61, 78, 135},
            )
            self.assertEqual(len(public["fixtures"]), 3)

    def test_fixture_record_keeps_score_and_status_for_external_match_cards(self):
        fixture = self.sample_fixture(1234, 1_800_000_000)
        fixture["league"] = {"id": 78, "name": "Bundesliga", "season": 2026}
        fixture["fixture"]["status"] = {"short": "2H", "elapsed": 67}
        fixture["goals"] = {"home": 2, "away": 1}
        from scripts.update_api_football_lineups import _fixture_record
        record = _fixture_record(fixture)
        self.assertEqual(record["fixture"]["status"], "2H")
        self.assertEqual(record["fixture"]["elapsed"], 67)
        self.assertEqual(record["goals"], {"home": 2, "away": 1})

    def test_legacy_cache_inside_cooldown_still_initializes_external_fixture_calendar(self):
        madrid = ZoneInfo("Europe/Madrid")
        now = int(datetime(2027, 1, 2, 18, 0, tzinfo=madrid).timestamp())
        fixtures = []
        for fixture_id, league_id, league_name in (
            (3001, 135, "Serie A"),
            (3002, 61, "Ligue 1"),
            (3003, 78, "Bundesliga"),
        ):
            fixture = self.sample_fixture(fixture_id, now + 2 * 3600)
            fixture["league"] = {"id": league_id, "name": league_name, "season": 2026}
            fixtures.append(fixture)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site, state_path = root / "dist", root / ".cache" / "state.json"
            state_path.parent.mkdir(parents=True)
            state_path.write_text(json.dumps({
                "schema": 1,
                "matches": [],
                "attempts": {},
                "last_successful_sync": datetime.fromtimestamp(now - 300, madrid).isoformat(),
                # Legacy cache deliberately has no league_fixtures_updated_at.
            }), encoding="utf-8")
            with patch("scripts.update_api_football_lineups._api_get", side_effect=[
                {"response": fixtures}, {"response": []}, {"response": []},
            ]) as api:
                result = refresh(site, state_path, "test-key", now)

            public = json.loads((site / "external-fixtures.json").read_text(encoding="utf-8"))
            self.assertEqual(api.call_count, 3)
            self.assertNotIn("cooldown_skipped", result)
            self.assertEqual(result["external_league_fixtures"], 3)
            self.assertEqual(len(public["fixtures"]), 3)

    def test_initialized_external_calendar_respects_recent_sync_cooldown(self):
        madrid = ZoneInfo("Europe/Madrid")
        now = int(datetime(2027, 1, 2, 18, 0, tzinfo=madrid).timestamp())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site, state_path = root / "dist", root / ".cache" / "state.json"
            state_path.parent.mkdir(parents=True)
            state_path.write_text(json.dumps({
                "schema": 1,
                "matches": [],
                "attempts": {},
                "league_fixtures": [{
                    "fixture": {"id": 4001, "timestamp": now + 3600},
                    "league": {"id": 135, "name": "Serie A"},
                }],
                "league_fixtures_updated_at": datetime.fromtimestamp(now - 300, madrid).isoformat(),
                "last_successful_sync": datetime.fromtimestamp(now - 300, madrid).isoformat(),
            }), encoding="utf-8")
            with patch("scripts.update_api_football_lineups._api_get") as api:
                result = refresh(site, state_path, "test-key", now)
            self.assertEqual(api.call_count, 0)
            self.assertEqual(result["cooldown_skipped"], 1)
            public = json.loads((site / "external-fixtures.json").read_text(encoding="utf-8"))
            self.assertEqual(len(public["fixtures"]), 1)

    def test_refresh_publishes_external_league_fixtures_from_existing_date_queries(self):
        madrid = ZoneInfo("Europe/Madrid")
        now = int(datetime(2027, 1, 2, 18, 0, tzinfo=madrid).timestamp())
        fixtures = []
        for fixture_id, league_id, league_name in (
            (2001, 135, "Serie A"),
            (2002, 61, "Ligue 1"),
            (2003, 78, "Bundesliga"),
            (2004, 39, "Premier League"),
        ):
            fixture = self.sample_fixture(fixture_id, now + 2 * 3600)
            fixture["league"] = {"id": league_id, "name": league_name, "season": 2026}
            fixtures.append(fixture)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site, state_path = root / "dist", root / ".cache" / "state.json"
            with patch("scripts.update_api_football_lineups._api_get", side_effect=[
                {"response": fixtures}, {"response": []}, {"response": []},
            ]) as api:
                result = refresh(site, state_path, "test-key", now)

            public = json.loads((site / "external-fixtures.json").read_text(encoding="utf-8"))
            self.assertEqual(api.call_count, 3)
            self.assertEqual(result["external_league_fixtures"], 3)
            self.assertEqual(
                {item["league"]["id"] for item in public["fixtures"]},
                {61, 78, 135},
            )
            self.assertNotIn("test-key", (site / "external-fixtures.json").read_text(encoding="utf-8"))

    def test_clean_lineups_keeps_starting_eleven_substitutes_and_grid(self):
        fixture = {"lineups": [{
            "team": {"id": 10, "name": "Home FC", "logo": "home.png"},
            "formation": "4-3-3",
            "coach": {"id": 1, "name": "Coach", "photo": "coach.png"},
            "startXI": [{"player": {"id": 7, "name": "Keeper", "number": 1, "pos": "G", "grid": "1:1"}}],
            "substitutes": [{"player": {"id": 8, "name": "Sub", "number": 12, "pos": "D", "grid": None}}],
        }]}
        cleaned = clean_lineups(fixture)
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(cleaned[0]["formation"], "4-3-3")
        self.assertEqual(cleaned[0]["startXI"][0]["id"], 7)
        self.assertEqual(cleaned[0]["substitutes"][0]["pos"], "D")
        self.assertEqual(cleaned[0]["startXI"][0]["grid"], "1:1")

    def test_recent_completed_and_near_future_fixtures_are_requested(self):
        now = 1_800_000_000
        state = {"matches": [], "attempts": {}}
        fixtures = [
            self.sample_fixture(1, now + 2 * 3600),
            self.sample_fixture(2, now + 72 * 3600),
            self.sample_fixture(3, now - 11 * 3600),
        ]
        self.assertEqual(update_state(state, fixtures, now), [1])

    def test_merge_details_preserves_previous_lineups_when_response_is_empty(self):
        now = 1_800_000_000
        state = {"matches": [], "attempts": {}}
        first = self.sample_fixture(1001, now + 3600)
        first["lineups"] = [{
            "team": {"id": 10, "name": "Home FC"},
            "formation": "4-3-3",
            "startXI": [{"player": {"id": 1, "name": "Player", "number": 1, "pos": "G", "grid": "1:1"}}],
            "substitutes": [],
        }]
        self.assertEqual(merge_details(state, [first], now), 1)
        state["matches"][0]["lineups"] = [{"team": {"id": 10, "name": "Home FC"}, "startXI": [{"id": 1}]}]
        empty = self.sample_fixture(1001, now + 3600)
        empty["lineups"] = []
        self.assertEqual(merge_details(state, [empty], now), 0)
        self.assertEqual(len(state["matches"][0]["lineups"]), 1)


if __name__ == "__main__":
    unittest.main()

import tempfile
import unittest
from pathlib import Path

from scripts.update_api_football_lineups import clean_lineups, merge_details, update_state


class ApiFootballLineupsTests(unittest.TestCase):
    def sample_fixture(self, fixture_id=1001, ts=1_800_000_000):
        return {
            "fixture": {"id": fixture_id, "date": "2027-01-02T18:00:00+01:00", "timestamp": ts,
                        "status": {"short": "NS"}, "venue": {"name": "Stadium"}},
            "league": {"id": 39, "name": "Premier League", "season": 2026},
            "teams": {"home": {"id": 10, "name": "Home FC", "logo": "home.png"},
                      "away": {"id": 20, "name": "Away FC", "logo": "away.png"}},
        }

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
        self.assertEqual(update_state(state, fixtures, now), [1, 3])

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

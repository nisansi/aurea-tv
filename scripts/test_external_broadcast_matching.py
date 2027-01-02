#!/usr/bin/env python3
"""Exercise the actual broadcast matcher injected into Áurea Sports."""
from __future__ import annotations

import json
import subprocess
import unittest

from scripts.patch_sports_center import INJECTED


class ExternalBroadcastMatchingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        start = INJECTED.index("const externalBroadcastAliases = {")
        end = INJECTED.index("\n const channelsMarkup", start)
        matcher = INJECTED[start:end]
        cls.javascript = r"""
const norm = value => String(value || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
const unique = values => [...new Set(values)];
const catalog = [{name:'DAZN 1'},{name:'DAZN 2'},{name:'Movistar Plus+'}];
const events = [
 {start:Date.parse('2027-01-03T20:33:00+01:00'),end:Date.parse('2027-01-03T22:35:00+01:00'),
  title:'DIRECTO Jornada 17: Lens - PSG T26/27 Ligue 1',i:0},
 {start:Date.parse('2027-01-04T20:20:00+01:00'),end:Date.parse('2027-01-04T22:30:00+01:00'),
  title:'DIRECTO FC Bayern München - Borussia Mönchengladbach Bundesliga',i:2},
 {start:Date.parse('2027-01-03T12:00:00+01:00'),end:Date.parse('2027-01-03T13:50:00+01:00'),
  title:'DIRECTO Inter - Sassuolo Serie A',i:1},
 {start:Date.parse('2027-01-03T10:00:00+01:00'),end:Date.parse('2027-01-03T11:00:00+01:00'),
  title:'Repetición Inter - Sassuolo Serie A',i:1},
 {start:Date.parse('2027-01-02T20:38:00+01:00'),end:Date.parse('2027-01-02T22:41:00+01:00'),
  title:'Jornada 17: Monza - Milan T26/27 Serie A Calcio',i:1}
];
const matches = [
 {home:'Roma',away:'Frosinone',start:Date.parse('2027-01-02T18:00:00+01:00'),
  end:Date.parse('2027-01-02T20:00:00+01:00'),channels:['DAZN 2']},
 {home:'AS Monaco',away:'OGC Nice',start:Date.parse('2027-01-02T21:00:00+01:00'),
  end:Date.parse('2027-01-02T23:00:00+01:00'),channels:['DAZN 1']}
];
""" + matcher + r"""
const cases = {
  mappedSeriesA: externalChannelNames({
    home:'AS Roma',away:'Frosinone',start:Date.parse('2027-01-02T18:00:00+01:00')
  }),
  rawLigue1: externalChannelNames({
    home:'Racing Club De Lens',away:'Paris Saint-Germain',start:Date.parse('2027-01-03T20:45:00+01:00')
  }),
  rawBundesliga: externalChannelNames({
    home:'Bayern Munich',away:'Borussia Mönchengladbach',start:Date.parse('2027-01-04T21:00:00+01:00')
  }),
  rawSeriesA: externalChannelNames({
    home:'Internazionale',away:'Sassuolo',start:Date.parse('2027-01-03T12:30:00+01:00')
  }),
  noUnrelatedReplay: externalChannelNames({
    home:'Inter',away:'Sassuolo',start:Date.parse('2027-01-03T16:00:00+01:00')
  }),
  apiFootballMonzaMilan: externalChannelNames({
    home:'Monza',away:'AC Milan',start:Date.parse('2027-01-02T21:00:00+01:00')
  })
};
console.log(JSON.stringify(cases));
"""

    def run_matcher(self):
        completed = subprocess.run(
            ["node", "-e", self.javascript],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return json.loads(completed.stdout.strip().splitlines()[-1])

    def test_epg_match_records_supply_known_series_a_and_ligue1_channels(self):
        result = self.run_matcher()
        self.assertEqual(result["mappedSeriesA"], ["DAZN 2"])

    def test_long_pregame_programme_can_cover_ligue1_kickoff(self):
        result = self.run_matcher()
        self.assertEqual(result["rawLigue1"], ["DAZN 1"])

    def test_club_aliases_match_bundesliga_names_with_accents(self):
        result = self.run_matcher()
        self.assertEqual(result["rawBundesliga"], ["Movistar Plus+"])

    def test_inter_name_variants_match_series_a(self):
        result = self.run_matcher()
        self.assertEqual(result["rawSeriesA"], ["DAZN 2"])

    def test_api_football_fixture_names_match_real_serie_a_epg_listing(self):
        result = self.run_matcher()
        self.assertEqual(result["apiFootballMonzaMilan"], ["DAZN 2"])

    def test_unrelated_replay_outside_kickoff_window_is_not_assigned(self):
        result = self.run_matcher()
        self.assertEqual(result["noUnrelatedReplay"], [])


if __name__ == "__main__":
    unittest.main()

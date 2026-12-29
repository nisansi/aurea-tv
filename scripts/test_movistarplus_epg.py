import unittest
import xml.etree.ElementTree as ET

from scripts.movistarplus_epg import (
    CHANNEL_MAP, FILLER_TITLES, merge_programmes, parse_programme, parse_xmltv_time,
)


class MovistarPlusEpgTests(unittest.TestCase):
    def test_sports_channel_ids_match_aurea_catalog(self):
        self.assertEqual(CHANNEL_MAP["mliga"], 13)
        self.assertEqual(CHANNEL_MAP["mligs"], 19)
        self.assertEqual(CHANNEL_MAP["daznli"], 24)
        self.assertEqual(CHANNEL_MAP["chapio"], 29)
        self.assertEqual(CHANNEL_MAP["mvf1"], 46)

    def test_parse_xmltv_timezone(self):
        self.assertEqual(parse_xmltv_time("20261229040000 +0000"), 1798516800000)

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

    def test_existing_schedule_wins_on_overlap(self):
        old = [{"start": 100, "end": 200, "title": "Original"}]
        incoming = [{"start": 150, "end": 250, "title": "New"}]
        merged, added = merge_programmes(old, incoming)
        self.assertEqual(added, 0)
        self.assertEqual(merged[0]["title"], "Original")


if __name__ == "__main__":
    unittest.main()

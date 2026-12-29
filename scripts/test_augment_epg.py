import unittest

from scripts.augment_epg import merge_programmes


class MergeProgrammesTests(unittest.TestCase):
    def test_keeps_existing_on_overlap_and_adds_gap(self):
        existing = [{"start": 100, "end": 200, "title": "Original"}]
        incoming = [
            {"start": 150, "end": 250, "title": "Overlapping backup"},
            {"start": 200, "end": 300, "title": "Next"},
        ]
        merged, added = merge_programmes(existing, incoming)
        self.assertEqual(added, 1)
        self.assertEqual([p["title"] for p in merged], ["Original", "Next"])

    def test_deduplicates_same_start_and_title(self):
        programme = {"start": 100, "end": 200, "title": "Same"}
        merged, added = merge_programmes([programme], [programme])
        self.assertEqual(added, 0)
        self.assertEqual(len(merged), 1)

    def test_rejects_invalid_intervals_and_empty_titles(self):
        incoming = [
            {"start": 200, "end": 100, "title": "Inverted"},
            {"start": 100, "end": 200, "title": " "},
            {"start": 100, "end": 200, "title": "Valid"},
        ]
        merged, added = merge_programmes([], incoming)
        self.assertEqual(added, 1)
        self.assertEqual(merged[0]["title"], "Valid")


if __name__ == "__main__":
    unittest.main()

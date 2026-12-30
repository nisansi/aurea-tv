import unittest

from scripts.refresh_with_diagnostics import (
    build_channel_diagnostics,
    instrument_refresh_source,
)


class BaseEpgDiagnosticTests(unittest.TestCase):
    def test_builds_real_mapping_event_and_empty_states(self):
        catalog = [{"name": "La 1"}, {"name": "La 2"}, {"name": "Cuatro"}]
        matches = {"rtve1": 0, "la2": 1}
        rows = {
            "rtve1": {
                1: {"title": "Informativo", "end": 150_000},
                2: {"title": "Programa antiguo", "end": 90_000},
            },
            "la2": {},
        }

        result = build_channel_diagnostics(catalog, matches, rows, now_ms=100_000)

        self.assertEqual(result[0]["status"], "has_valid_events")
        self.assertEqual(result[0]["valid_events"], 1)
        self.assertEqual(result[0]["source_ids"], ["rtve1"])
        self.assertEqual(result[1]["status"], "mapped_no_programmes")
        self.assertEqual(result[1]["valid_events"], 0)
        self.assertEqual(result[2]["status"], "no_source_mapping")

    def test_does_not_count_expired_programmes_as_current_coverage(self):
        catalog = [{"name": "Antena 3"}]
        result = build_channel_diagnostics(
            catalog,
            {"a3": 0},
            {"a3": {1: {"title": "Emitido", "end": 99_999}}},
            now_ms=100_000,
        )
        self.assertEqual(result[0]["status"], "mapped_no_programmes")

    def test_instruments_only_the_known_base_parser_call(self):
        source = (
            "urls = []\n"
            "def read(n):\n"
            "    match, rows, channel_icons = parse_xmltv(stream, n, catalog, int(start), int(end))\n"
            "    return match, rows, channel_icons\n"
        )
        updated = instrument_refresh_source(source)
        self.assertIn("_AUREA_BASE_DIAGNOSTICS = {}", updated)
        self.assertIn(
            "_AUREA_BASE_DIAGNOSTICS[n] = _aurea_build_channel_diagnostics(catalog, match, rows)",
            updated,
        )

    def test_refuses_unknown_refresh_structure(self):
        with self.assertRaises(ValueError):
            instrument_refresh_source("def read(index):\n    pass\n")


if __name__ == "__main__":
    unittest.main()

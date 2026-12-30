import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_channel_maps import EXPECTED_CHANNELS, validate


class ChannelMapValidationTests(unittest.TestCase):
    def test_all_provider_maps_match_the_real_catalogue_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "channels.json").write_text(
                json.dumps([{"name": name} for name in EXPECTED_CHANNELS]),
                encoding="utf-8",
            )
            counts = validate(root)
            self.assertEqual(len(EXPECTED_CHANNELS), 56)
            self.assertGreaterEqual(counts["Open-EPG Spain"], 20)

    def test_catalogue_reordering_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            changed = list(EXPECTED_CHANNELS)
            changed[13], changed[14] = changed[14], changed[13]
            (root / "channels.json").write_text(
                json.dumps([{"name": name} for name in changed]),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                validate(root)


if __name__ == "__main__":
    unittest.main()

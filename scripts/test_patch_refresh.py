import unittest

from scripts.patch_refresh import (
    OLD_HEALTH, OLD_MAPS, OLD_URLS, NEW_HEALTH, NEW_MAPS, NEW_URLS,
    patch_content,
)


class RefreshPatchTests(unittest.TestCase):
    def test_adds_open_epg_source(self):
        source = "\n".join((OLD_URLS, OLD_MAPS, OLD_HEALTH))
        patched = patch_content(source)
        self.assertIn(NEW_URLS, patched)
        self.assertIn(NEW_MAPS, patched)
        self.assertIn(NEW_HEALTH, patched)

    def test_patch_is_idempotent(self):
        source = "\n".join((NEW_URLS, NEW_MAPS, NEW_HEALTH))
        self.assertEqual(patch_content(source), source)

    def test_refuses_unexpected_configuration(self):
        with self.assertRaises(ValueError):
            patch_content("different refresh implementation")


if __name__ == "__main__":
    unittest.main()

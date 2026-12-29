import unittest

from scripts.patch_pwa import OLD, SAFE, patch_content


class PwaPatchTests(unittest.TestCase):
    def test_patches_the_single_tick_function(self):
        source = "before;" + OLD + ";after"
        self.assertEqual(patch_content(source), "before;" + SAFE + ";after")

    def test_is_idempotent_for_safe_function(self):
        self.assertEqual(patch_content(SAFE), SAFE)

    def test_refuses_unexpected_source(self):
        with self.assertRaises(ValueError):
            patch_content("different source")


if __name__ == "__main__":
    unittest.main()

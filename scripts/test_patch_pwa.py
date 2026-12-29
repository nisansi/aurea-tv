import unittest

from scripts.patch_pwa import NEW, OLD, patch_content


class PwaPatchTests(unittest.TestCase):
    def test_patches_the_single_tick_function(self):
        source = "before;" + OLD + ";after"
        self.assertEqual(patch_content(source), "before;" + NEW + ";after")

    def test_is_idempotent(self):
        self.assertEqual(patch_content(NEW), NEW)

    def test_refuses_unexpected_source(self):
        with self.assertRaises(ValueError):
            patch_content("different source")


if __name__ == "__main__":
    unittest.main()

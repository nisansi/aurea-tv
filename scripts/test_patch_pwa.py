import unittest

from scripts.patch_pwa import (
    OLD_TICK, SAFE_TICK, OLD_DECL, SAFE_DECL, OLD_FETCH, SAFE_FETCH,
    OLD_SUCCESS, SAFE_SUCCESS, OLD_SW_CACHE, SAFE_SW_CACHE,
    OLD_SW_FALLBACK, SAFE_SW_FALLBACK, patch_content,
    patch_index_content, patch_sw_content,
)


class PwaPatchTests(unittest.TestCase):
    def test_patches_the_single_tick_function(self):
        source = "before;" + OLD_TICK + ";after"
        self.assertEqual(patch_content(source), "before;" + SAFE_TICK + ";after")

    def test_is_idempotent_for_safe_tick(self):
        self.assertEqual(patch_content(SAFE_TICK), SAFE_TICK)

    def test_patches_index_to_expose_stale_guide_status(self):
        source = ";".join([OLD_DECL, OLD_FETCH, OLD_SUCCESS, OLD_TICK])
        expected = ";".join([SAFE_DECL, SAFE_FETCH, SAFE_SUCCESS, SAFE_TICK])
        self.assertEqual(patch_index_content(source), expected)

    def test_index_patch_is_idempotent(self):
        source = ";".join([SAFE_DECL, SAFE_FETCH, SAFE_SUCCESS, SAFE_TICK])
        self.assertEqual(patch_index_content(source), source)

    def test_service_worker_marks_cached_guide_as_stale(self):
        source = OLD_SW_CACHE + ";try{fetch()}"+OLD_SW_FALLBACK
        result = patch_sw_content(source)
        self.assertIn(SAFE_SW_CACHE, result)
        self.assertIn(SAFE_SW_FALLBACK, result)
        self.assertIn("X-Aurea-Stale", result)

    def test_service_worker_patch_is_idempotent(self):
        source = SAFE_SW_CACHE + ";try{fetch()}" + SAFE_SW_FALLBACK
        self.assertEqual(patch_sw_content(source), source)

    def test_refuses_unexpected_index_source(self):
        with self.assertRaises(ValueError):
            patch_index_content("different source")

    def test_refuses_unexpected_service_worker_source(self):
        with self.assertRaises(ValueError):
            patch_sw_content("different source")


if __name__ == "__main__":
    unittest.main()

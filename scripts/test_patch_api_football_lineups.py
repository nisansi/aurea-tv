import tempfile
import unittest
from pathlib import Path

from scripts.patch_api_football_lineups import apply


class ApiFootballPatchTests(unittest.TestCase):
    def make_package(self, root: Path):
        web = root / "dist"
        web.mkdir(parents=True)
        js = """/* AUREA_MATCH_CENTER_V1 */
const mcPhoto = p => { const src=''; return /^https:\\/\\/a\\.espncdn\\.com\\//i.test(src)?src:''; };
function drawGame() {}
drawGame = function() {};
function lineups(d) { return ''; }
function pitch3(d) { return ''; }
"""
        (web / "signature.js").write_text(js, encoding="utf-8")
        (web / "sw.js").write_text("const CACHE='aurea-shell-v17'; const assets=[];", encoding="utf-8")

    def test_installs_adapter_and_bumps_offline_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_package(root)
            result = apply(root)
            js = (root / "dist" / "signature.js").read_text(encoding="utf-8")
            sw = (root / "dist" / "sw.js").read_text(encoding="utf-8")
            self.assertEqual(result["api_lineups_marker"], 1)
            self.assertIn("AUREA_API_FOOTBALL_LINEUPS_V1", js)
            self.assertIn("media.api-sports.io", js)
            self.assertIn("aurea-shell-v18", sw)

    def test_second_application_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_package(root)
            apply(root)
            first = (root / "dist" / "signature.js").read_text(encoding="utf-8")
            second_result = apply(root)
            second = (root / "dist" / "signature.js").read_text(encoding="utf-8")
            self.assertEqual(first, second)
            self.assertEqual(second_result["api_lineups_marker"], 1)


if __name__ == "__main__":
    unittest.main()

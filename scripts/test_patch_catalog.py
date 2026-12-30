import json
import tempfile
import unittest
from pathlib import Path

from scripts.patch_catalog import CHANNEL_EXTENSIONS, extend_catalog


class PatchCatalogTests(unittest.TestCase):
    def make_package(self, root: Path) -> None:
        (root / "dist").mkdir()
        base = [
            {"category": "Deportes", "sub": "Baloncesto", "name": "DAZN ACB", "ids": [], "aliases": ["DAZN ABC", "DAZN Baloncesto"]},
            {"category": "Deportes", "sub": "Baloncesto", "name": "M+ Baloncesto", "ids": [], "aliases": ["Movistar Baloncesto", "Baloncesto por M+"]},
        ]
        (root / "channels.json").write_text(json.dumps(base), encoding="utf-8")
        (root / "tests").mkdir()
        cache_dir = root / "tests" / "__pycache__"
        cache_dir.mkdir()
        (cache_dir / "test_epg_engine.cpython-312.pyc").write_bytes(b"stale-bytecode")
        (root / "tests" / "test_epg_engine.py").write_text(
            "def test_catalog_has_exactly_50_unique_channels(self):\n"
            "    self.assertEqual(\n"
            "        len(CATALOG),\n"
            "        50,\n"
            "    )\n"
            "    self.assertEqual(len({c['name'] for c in CATALOG}), 50)\n"
            "def test_all_50_catalog_names_resolve_for_each_source(self):\n",
            encoding="utf-8",
        )
        (root / "dist" / "index.html").write_text(
            "<script>const catalog=" + json.dumps(base, ensure_ascii=False) + ";\n</script>",
            encoding="utf-8",
        )

    def test_appends_six_independent_channels_and_syncs_browser_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_package(root)
            stats = extend_catalog(root)
            catalog = json.loads((root / "channels.json").read_text(encoding="utf-8"))
            html = (root / "dist" / "index.html").read_text(encoding="utf-8")
            embedded_start = html.index("const catalog=") + len("const catalog=")
            embedded_end = html.index(";", embedded_start)
            embedded = json.loads(html[embedded_start:embedded_end])
            self.assertEqual(stats["catalog_channels"], 8)
            self.assertEqual(stats["added_channels"], 6)
            self.assertEqual([item["name"] for item in catalog[:2]], ["DAZN ACB", "M+ Baloncesto"])
            self.assertEqual([item["name"] for item in catalog[2:]], [item["name"] for item in CHANNEL_EXTENSIONS])
            self.assertEqual([item["name"] for item in embedded], [item["name"] for item in catalog])
            self.assertTrue(all(item["category"] == "Deportes" and item["sub"] == "Baloncesto" for item in catalog[2:]))
            engine_test = (root / "tests" / "test_epg_engine.py").read_text(encoding="utf-8")
            self.assertIn("len(CATALOG)", engine_test)
            self.assertIn("56,", engine_test)
            self.assertNotIn("50,", engine_test)
            self.assertIn("self.assertEqual(len({c['name'] for c in CATALOG}), 56)", engine_test)
            self.assertNotIn("self.assertEqual(len({c['name'] for c in CATALOG}), 50)", engine_test)
            self.assertIn("test_catalog_has_exactly_56_unique_channels", engine_test)
            self.assertIn("test_all_catalog_names_resolve_for_each_source", engine_test)
            self.assertFalse((root / "tests" / "__pycache__").exists())
            self.assertFalse((root / "tests" / "__pycache__" / "test_epg_engine.cpython-312.pyc").exists())
            engine_test = (root / "tests" / "test_epg_engine.py").read_text(encoding="utf-8")
            self.assertRegex(
                engine_test,
                r"assertEqual\s*\(\s*len\s*\(\s*CATALOG\s*\)\s*,\s*56\s*,?\s*\)",
            )
            self.assertNotRegex(
                engine_test,
                r"assertEqual\s*\(\s*len\s*\(\s*CATALOG\s*\)\s*,\s*50\s*,?\s*\)",
            )
            self.assertIn("test_all_catalog_names_resolve_for_each_source", engine_test)

    def test_extension_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_package(root)
            first = extend_catalog(root)
            second = extend_catalog(root)
            self.assertEqual(first["added_channels"], 6)
            self.assertEqual(second["added_channels"], 0)
            self.assertEqual(second["catalog_channels"], 8)

    def test_rejects_mismatched_packaged_and_embedded_catalogues(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_package(root)
            index = root / "dist" / "index.html"
            index.write_text("<script>const catalog=[];</script>", encoding="utf-8")
            with self.assertRaises(ValueError):
                extend_catalog(root)


if __name__ == "__main__":
    unittest.main()

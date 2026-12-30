#!/usr/bin/env python3
"""Append verified secondary basketball channels to the extracted Áurea package.

The source ZIP can remain on its 50-channel base: every Pages deployment applies
this idempotent extension before EPG ingestion and static validation. Original
channel positions are never reordered.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path
from typing import Any

CHANNEL_EXTENSIONS: list[dict[str, Any]] = [
    {"category": "Deportes", "sub": "Baloncesto", "name": "DAZN Baloncesto 2", "ids": [], "aliases": []},
    {"category": "Deportes", "sub": "Baloncesto", "name": "DAZN Baloncesto 3", "ids": [], "aliases": []},
    {"category": "Deportes", "sub": "Baloncesto", "name": "M+ Baloncesto 2", "ids": [], "aliases": []},
    {"category": "Deportes", "sub": "Baloncesto", "name": "M+ Baloncesto 3", "ids": [], "aliases": []},
    {"category": "Deportes", "sub": "Baloncesto", "name": "M+ Baloncesto 4", "ids": [], "aliases": []},
    {"category": "Deportes", "sub": "Baloncesto", "name": "M+ Baloncesto 5", "ids": [], "aliases": []},
]


def extract_catalog_array(source: str) -> tuple[int, int, list[dict[str, Any]]]:
    """Find and parse the JSON-compatible const catalog array without a fragile regex."""
    marker = "const catalog"
    marker_pos = source.find(marker)
    if marker_pos < 0:
        raise ValueError("No se encontró la declaración const catalog en dist/index.html")
    equals_pos = source.find("=", marker_pos + len(marker))
    if equals_pos < 0:
        raise ValueError("La declaración const catalog no contiene '='")
    start = equals_pos + 1
    while start < len(source) and source[start].isspace():
        start += 1
    if start >= len(source) or source[start] != "[":
        raise ValueError("La declaración const catalog no contiene un array")

    depth = 0
    quote = None
    escaped = False
    end = None
    for pos in range(start, len(source)):
        char = source[pos]
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                end = pos + 1
                break

    if end is None:
        raise ValueError("El array const catalog no tiene cierre")
    try:
        catalog = json.loads(source[start:end])
    except json.JSONDecodeError as exc:
        raise ValueError(f"El catálogo incrustado no es JSON válido: {exc}") from exc
    if not isinstance(catalog, list) or not all(isinstance(item, dict) for item in catalog):
        raise ValueError("El catálogo incrustado no es una lista de objetos")
    return start, end, catalog


def validate_names(catalog: list[dict[str, Any]], label: str) -> list[str]:
    names = [str(item.get("name") or "").strip() for item in catalog]
    if any(not name for name in names):
        raise ValueError(f"{label} contiene nombres de canal vacíos")
    if len(names) != len(set(names)):
        raise ValueError(f"{label} contiene nombres de canal duplicados")
    return names


def extend_catalog(package_dir: Path) -> dict[str, Any]:
    package_dir = package_dir.resolve()
    catalog_path = package_dir / "channels.json"
    index_path = package_dir / "dist" / "index.html"
    if not catalog_path.is_file() or not index_path.is_file():
        raise FileNotFoundError("El paquete debe contener channels.json y dist/index.html")

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if not isinstance(catalog, list) or not all(isinstance(item, dict) for item in catalog):
        raise ValueError("channels.json no contiene una lista de canales válida")
    names = validate_names(catalog, "channels.json")

    index_html = index_path.read_text(encoding="utf-8")
    array_start, array_end, embedded_catalog = extract_catalog_array(index_html)
    embedded_names = validate_names(embedded_catalog, "const catalog")
    if embedded_names != names:
        raise ValueError("channels.json y const catalog no tienen el mismo orden de canales")

    added = []
    for extension in CHANNEL_EXTENSIONS:
        name = extension["name"]
        if name in names:
            continue
        catalog.append(dict(extension))
        embedded_catalog.append(dict(extension))
        names.append(name)
        added.append(name)

    if validate_names(catalog, "channels.json") != validate_names(embedded_catalog, "const catalog"):
        raise ValueError("La extensión ha desincronizado los catálogos")

    catalog_json = json.dumps(embedded_catalog, ensure_ascii=False, separators=(",", ":"))
    updated_html = index_html[:array_start] + catalog_json + index_html[array_end:]
    if updated_html != index_html:
        temp_html = index_path.with_suffix(".html.tmp")
        temp_html.write_text(updated_html, encoding="utf-8")
        temp_html.replace(index_path)

    temp_catalog = catalog_path.with_suffix(".json.tmp")
    temp_catalog.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temp_catalog.replace(catalog_path)

    # Keep the package's own engine regression test aligned with the extended catalogue.
    engine_test_path = package_dir / "tests" / "test_epg_engine.py"
    if not engine_test_path.is_file():
        raise FileNotFoundError("No se encontró tests/test_epg_engine.py en el paquete")
    engine_test = engine_test_path.read_text(encoding="utf-8")
    old_test_name = "def test_catalog_has_exactly_50_unique_channels(self):"
    new_test_name = "def test_catalog_has_exactly_56_unique_channels(self):"
    if old_test_name in engine_test:
        engine_test = engine_test.replace(old_test_name, new_test_name)
    elif new_test_name not in engine_test:
        raise ValueError("No se encontró el test de longitud del catálogo de 50/56 canales")

    count_pattern = re.compile(r"(assertEqual\s*\(\s*len\s*\(\s*CATALOG\s*\)\s*,\s*)50(\s*,?\s*\))")
    engine_test, count_replacements = count_pattern.subn(r"\g<1>56\2", engine_test)
    engine_test = engine_test.replace(
        "self.assertEqual(len({c['name'] for c in CATALOG}), 50)",
        "self.assertEqual(len({c['name'] for c in CATALOG}), 56)",
    )
    if count_replacements == 0 and not re.search(
        r"assertEqual\s*\(\s*len\s*\(\s*CATALOG\s*\)\s*,\s*56\s*\)",
        engine_test,
    ):
        raise ValueError("No se pudo actualizar la aserción de longitud del catálogo a 56")

    engine_test = engine_test.replace(
        "def test_all_50_catalog_names_resolve_for_each_source(self):",
        "def test_all_catalog_names_resolve_for_each_source(self):",
    )
    test_temp = engine_test_path.with_suffix(".py.tmp")
    test_temp.write_text(engine_test, encoding="utf-8")
    test_temp.replace(engine_test_path)
    final_test = engine_test_path.read_text(encoding="utf-8")
    old_assertion = re.compile(r"assertEqual\s*\(\s*len\s*\(\s*CATALOG\s*\)\s*,\s*50\s*,?\s*\)")
    new_assertion = re.compile(r"assertEqual\s*\(\s*len\s*\(\s*CATALOG\s*\)\s*,\s*56\s*,?\s*\)")
    if (
        old_assertion.search(final_test)
        or not new_assertion.search(final_test)
        or "self.assertEqual(len({c['name'] for c in CATALOG}), 50)" in final_test
        or "self.assertEqual(len({c['name'] for c in CATALOG}), 56)" not in final_test
    ):
        raise ValueError("La prueba interna del motor no quedó actualizada a 56 canales")
    for line_number, line in enumerate(final_test.splitlines(), start=1):
        if "CATALOG" in line or "test_catalog_has_exactly" in line:
            print(f"ENGINE_TEST_SOURCE[{line_number}]: {line!r}")
    print(f"Prueba del motor EPG actualizada: {engine_test_path}")
    for cache_dir in package_dir.rglob("__pycache__"):
        shutil.rmtree(cache_dir, ignore_errors=True)
    for bytecode_file in package_dir.rglob("*.pyc"):
        bytecode_file.unlink(missing_ok=True)

    return {
        "catalog_channels": len(catalog),
        "added_channels": len(added),
        "added_names": added,
        "engine_catalog_test_updated": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    stats = extend_catalog(args.package)
    print("Catálogo ampliado:", json.dumps(stats, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Run the bundled base refresh while retaining truthful per-channel XMLTV diagnostics."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

try:
    from scripts.epg_health import record_source_check
except ModuleNotFoundError:
    from epg_health import record_source_check

SOURCE_NAMES = {0: "EPG dobleM", 1: "EPGShare", 2: "TDTChannels"}
READ_MARKER = "def read(n):"
PARSE_LINE = "    match, rows, channel_icons = parse_xmltv(stream, n, catalog, int(start), int(end))"


def build_channel_diagnostics(
    catalog: list[dict[str, Any]],
    matches: dict[str, int],
    rows: dict[str, dict[int, dict[str, Any]]],
    now_ms: int | None = None,
) -> list[dict[str, Any]]:
    """Build source-specific diagnostics from the parser's actual resolved IDs."""
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    ids_by_index: dict[int, set[str]] = defaultdict(set)
    events_by_index: dict[int, int] = defaultdict(int)

    for source_id, index in matches.items():
        if not isinstance(index, int) or not 0 <= index < len(catalog):
            continue
        ids_by_index[index].add(str(source_id))
        for programme in rows.get(source_id, {}).values():
            end = programme.get("end")
            if isinstance(end, (int, float)) and end > now_ms:
                events_by_index[index] += 1

    diagnostics = []
    for index, channel in enumerate(catalog):
        source_ids = sorted(ids_by_index.get(index, set()))
        valid_events = events_by_index.get(index, 0)
        diagnostics.append({
            "channel": channel.get("name", f"channel-{index}"),
            "source_ids": source_ids,
            "valid_events": valid_events,
            "status": (
                "has_valid_events" if valid_events else
                "mapped_no_programmes" if source_ids else
                "no_source_mapping"
            ),
        })
    return diagnostics


def instrument_refresh_source(source: str) -> str:
    """Add a small in-memory tap to the bundled read() function, failing closed."""
    if source.count(READ_MARKER) != 1:
        raise ValueError("No se reconoce la función read(n) del refresco base")
    if source.count(PARSE_LINE) != 1:
        raise ValueError("No se reconoce la llamada única a parse_xmltv del refresco base")

    source = source.replace(
        READ_MARKER,
        "_AUREA_BASE_DIAGNOSTICS = {}\n\n" + READ_MARKER,
        1,
    )
    source = source.replace(
        PARSE_LINE,
        PARSE_LINE + "\n    _AUREA_BASE_DIAGNOSTICS[n] = _aurea_build_channel_diagnostics(catalog, match, rows)",
        1,
    )
    return source


def attach_diagnostics(guide_path: Path, diagnostics_by_source: dict[int, list[dict[str, Any]]]) -> dict[str, int]:
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    catalog_path = guide_path.parent.parent / "channels.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    health = guide.setdefault("health", [])
    summary: dict[str, int] = {}

    for source_index, source_name in SOURCE_NAMES.items():
        entry = next((item for item in health if item.get("name") == source_name), None)
        if entry is None:
            entry = {"name": source_name, "ok": False}
            health.append(entry)

        diagnostics = diagnostics_by_source.get(source_index)
        if diagnostics is None:
            status = "source_error" if entry.get("ok") is False else "diagnostics_missing"
            diagnostics = [{
                "channel": channel.get("name", f"channel-{index}"),
                "source_ids": [],
                "valid_events": 0,
                "status": status,
            } for index, channel in enumerate(catalog)]

        entry["channel_diagnostics"] = diagnostics
        summary[source_name] = sum(item["status"] == "has_valid_events" for item in diagnostics)

    temporary = guide_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(guide, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(guide_path)
    for source_name in SOURCE_NAMES.values():
        entry = next(item for item in health if item.get("name") == source_name)
        record_source_check(
            guide_path.parent.parent,
            source_name,
            bool(entry.get("ok")),
            entry.get("error") or entry.get("last_error"),
        )
    return summary


def run_refresh(package_dir: Path) -> dict[str, int]:
    package_dir = package_dir.resolve()
    refresh_path = package_dir / "refresh.py"
    guide_path = package_dir / "dist" / "guide.json"
    if not refresh_path.is_file() or not guide_path.parent.is_dir():
        raise FileNotFoundError("No se encuentra el paquete EPG base esperado")

    source = instrument_refresh_source(refresh_path.read_text(encoding="utf-8"))
    original_cwd = Path.cwd()
    original_argv = sys.argv[:]
    sys.path.insert(0, str(package_dir))
    namespace = {
        "__name__": "__main__",
        "__file__": str(refresh_path),
        "__package__": None,
        "__builtins__": __builtins__,
        "_aurea_build_channel_diagnostics": build_channel_diagnostics,
    }
    try:
        os.chdir(package_dir)
        sys.argv = [str(refresh_path)]
        exec(compile(source, str(refresh_path), "exec"), namespace)
    finally:
        os.chdir(original_cwd)
        sys.argv = original_argv
        try:
            sys.path.remove(str(package_dir))
        except ValueError:
            pass

    diagnostics = namespace.get("_AUREA_BASE_DIAGNOSTICS", {})
    return attach_diagnostics(guide_path, diagnostics)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    try:
        summary = run_refresh(args.package)
    except Exception as exc:
        for source_name in SOURCE_NAMES.values():
            record_source_check(args.package, source_name, False, str(exc))
        raise
    for name, count in summary.items():
        print(f"{name}: {count} canales con emisiones válidas según su XMLTV.")
    print(f"Diagnósticos individuales guardados para las {len(SOURCE_NAMES)} fuentes primarias.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

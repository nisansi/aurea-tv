#!/usr/bin/env python3
"""Supplement Áurea's guide with independent XMLTV feeds without inventing data."""
from __future__ import annotations

import argparse
import gzip
import io
import json
try:
    from scripts.epg_health import record_source_check, read_response_limited, urlopen_with_retry
except ModuleNotFoundError:
    from epg_health import record_source_check, read_response_limited, urlopen_with_retry
import sys
import unicodedata
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

FEEDS = [
    ("Teleonline EPG", "https://teleonline.github.io/epg/epg.xml.gz"),
    ("JoomBall España", "https://raw.githubusercontent.com/JoomBall/miEPG-src/main/countries/es/EPG.xml"),
]
USER_AGENT = "AureaTV-EPG/1.0 (+https://github.com/nisansi/aurea-tv)"


def merge_programmes(existing: list[dict], incoming: list[dict]) -> tuple[list[dict], int]:
    """Append only finite, valid, non-overlapping programmes; existing data has priority."""
    import math

    def valid_interval(programme: object) -> bool:
        if not isinstance(programme, dict):
            return False
        start, end = programme.get("start"), programme.get("end")
        title = programme.get("title")
        if not isinstance(title, str) or not title.strip():
            return False
        if (
            not isinstance(start, (int, float)) or isinstance(start, bool)
            or not isinstance(end, (int, float)) or isinstance(end, bool)
        ):
            return False
        try:
            return math.isfinite(start) and math.isfinite(end) and start < end
        except (OverflowError, TypeError, ValueError):
            return False

    def normalized_title(value: str) -> str:
        value = " ".join(value.split()).casefold()
        return "".join(
            char for char in unicodedata.normalize("NFKD", value)
            if not unicodedata.combining(char)
        )

    merged = [dict(p) for p in existing if valid_interval(p)]
    candidates = [p for p in incoming if valid_interval(p)]
    added = 0
    for candidate in sorted(candidates, key=lambda p: (p["start"], p["end"])):
        start, end = candidate["start"], candidate["end"]
        if any(
            p["start"] == start
            and normalized_title(p["title"]) == normalized_title(candidate["title"])
            for p in merged
        ):
            continue
        if any(p["start"] < end and p["end"] > start for p in merged):
            continue
        merged.append(dict(candidate))
        added += 1
    merged.sort(key=lambda p: (p["start"], p["end"]))
    return merged, added


MAX_COMPRESSED_BYTES = 30 * 1024 * 1024
MAX_XML_BYTES = 100 * 1024 * 1024


def fetch_feed(url: str, timeout: int = 120) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/gzip, application/xml, */*"},
    )
    with urlopen_with_retry(request, timeout=timeout) as response:
        payload = read_response_limited(response, MAX_COMPRESSED_BYTES)
    if payload[:2] == b"\x1f\x8b":
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(payload)) as stream:
            payload = stream.read(MAX_XML_BYTES + 1)
        if len(payload) > MAX_XML_BYTES:
            raise ValueError("La fuente supera el límite XML descomprimido")
    elif len(payload) > MAX_XML_BYTES:
        raise ValueError("La fuente supera el límite XML permitido")
    if not payload.lstrip().startswith(b"<?xml") and b"<tv" not in payload[:4096]:
        raise ValueError("La fuente no ha devuelto un documento XMLTV reconocible")
    return payload


def build_channel_diagnostics(catalog: list[dict], matches: dict[str, int],
                              rows: dict[str, dict], now_ms: int | None = None) -> list[dict]:
    """Normalize provider XMLTV matches into one entry per catalogue channel."""
    now_ms = int(datetime.now().timestamp() * 1000) if now_ms is None else now_ms
    ids_by_index: dict[int, list[str]] = {}
    valid_by_index: dict[int, int] = {}
    for channel_code, index in matches.items():
        if not isinstance(index, int) or not 0 <= index < len(catalog):
            continue
        ids_by_index.setdefault(index, []).append(str(channel_code))
        future_events = sum(
            1 for programme in rows.get(channel_code, {}).values()
            if isinstance(programme.get("end"), (int, float)) and programme["end"] > now_ms
        )
        valid_by_index[index] = valid_by_index.get(index, 0) + future_events
    diagnostics = []
    for index, channel in enumerate(catalog):
        ids = sorted(ids_by_index.get(index, []))
        valid = valid_by_index.get(index, 0)
        diagnostics.append({
            "channel": channel.get("name", f"channel-{index}"),
            "source_ids": ids,
            "valid_events": valid,
            "status": (
                "has_valid_events" if valid else
                "mapped_no_programmes" if ids else "no_source_mapping"
            ),
        })
    return diagnostics

def augment(package_dir: Path) -> dict:
    package_dir = package_dir.resolve()
    sys.path.insert(0, str(package_dir))
    from epg_engine import MADRID, parse_xmltv

    guide_path = package_dir / "dist" / "guide.json"
    catalog_path = package_dir / "channels.json"
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

    now = datetime.now(MADRID)
    now_ms = int(now.timestamp() * 1000)
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start_ms = int(day.timestamp() * 1000)
    end_ms = int((day + timedelta(days=7)).timestamp() * 1000)

    current_by_name = {channel.get("name"): channel for channel in guide.get("channels", [])}
    matched_all: set[int] = set()
    provider_stats = []
    total_added_programmes = 0
    total_added_channels = 0

    for provider_name, url in FEEDS:
        try:
            xml = fetch_feed(url)
            matches, rows, _ = parse_xmltv(io.BytesIO(xml), 3, catalog, start_ms, end_ms)
            channel_diagnostics = build_channel_diagnostics(catalog, matches, rows, now_ms=now_ms)
            by_index: dict[int, list[dict]] = {}
            for channel_code, programmes in rows.items():
                index = matches.get(channel_code)
                if index is not None:
                    by_index.setdefault(index, []).extend(programmes.values())

            added_programmes = 0
            added_channels = 0
            channels_with_data = 0
            for index, programmes in by_index.items():
                if not programmes:
                    continue
                name = catalog[index]["name"]
                current = current_by_name.get(name)
                if current is None:
                    current = {"name": name, "source": 3, "updated": now_ms, "shows": []}
                    guide.setdefault("channels", []).append(current)
                    current_by_name[name] = current
                    added_channels += 1
                merged, added = merge_programmes(current.get("shows", []), programmes)
                current["shows"] = merged
                if added:
                    current["updated"] = now_ms
                    added_programmes += added
                if merged:
                    channels_with_data += 1

            matched_all.update(matches.values())
            total_added_programmes += added_programmes
            total_added_channels += added_channels
            provider_stats.append({
                "name": provider_name,
                # A valid feed with no channel matches is reachable, but has no
                # useful coverage. Keep transport health separate from coverage.
                "ok": True,
                "request_ok": True,
                "coverage_ok": bool(matches),
                "count": channels_with_data,
                "matched": len(set(matches.values())),
                "added_programmes": added_programmes,
                "channel_diagnostics": channel_diagnostics,
            })
            print(f"{provider_name}: {len(set(matches.values()))} canales asociados; "
                  f"{channels_with_data} con datos; {added_programmes} emisiones nuevas")
        except Exception as exc:
            print(f"{provider_name} no disponible; se conserva el resto de fuentes: "
                  f"{type(exc).__name__}: {exc}")
            provider_stats.append({
                "name": provider_name, "ok": False, "request_ok": False, "count": 0,
                "matched": 0, "added_programmes": 0,
                "channel_diagnostics": [
                    {"channel": channel.get("name", f"channel-{index}"),
                     "source_ids": [], "valid_events": 0, "status": "source_error"}
                    for index, channel in enumerate(catalog)
                ],
            })

    guide["channels"].sort(
        key=lambda c: next((i for i, item in enumerate(catalog) if item["name"] == c.get("name")), 999)
    )
    matched_indices = set(guide.get("matched", []))
    matched_indices.update(matched_all)
    guide["matched"] = sorted(matched_indices)

    health = guide.setdefault("health", [])
    provider_names = {name for name, _ in FEEDS}
    health[:] = [item for item in health if item.get("name") not in provider_names]
    health.extend(provider_stats)

    # refresh.py owns the global update timestamp.
    temporary = guide_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(guide, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(guide_path)
    return {
        "providers": provider_stats,
        "new_channels": total_added_channels,
        "added_programmes": total_added_programmes,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    try:
        stats = augment(args.package)
        print("Resumen de fuentes adicionales:", json.dumps(stats, ensure_ascii=False))
        for provider in stats.get("providers", []):
            record_source_check(
                args.package,
                provider["name"],
                provider.get("request_ok", False),
                None if provider.get("request_ok", False) else "No se pudo descargar o procesar la fuente",
            )
    except Exception as exc:
        for provider_name in ("Teleonline EPG", "JoomBall España"):
            record_source_check(args.package, provider_name, False, str(exc))
        print(f"Fuentes EPG secundarias no disponibles; se conserva el resto de la guía: {type(exc).__name__}: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

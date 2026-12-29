#!/usr/bin/env python3
"""Supplement Áurea's guide with a second, independently maintained XMLTV feed.

The feed is treated as a fallback: existing programmes win on overlapping
intervals, and no synthetic programmes are created.
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import sys
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

FEEDS = [\n    ("Teleonline EPG", "https://teleonline.github.io/epg/epg.xml.gz"),\n    ("JoomBall España", "https://raw.githubusercontent.com/JoomBall/miEPG-src/main/countries/es/EPG.xml"),\n]
USER_AGENT = "AureaTV-EPG/1.0 (+https://github.com/nisansi/aurea-tv)"


def merge_programmes(existing: list[dict], incoming: list[dict]) -> tuple[list[dict], int]:
    """Append only non-overlapping, valid programmes; existing data has priority."""
    merged = [dict(p) for p in existing if p.get("title") and p.get("start", 0) < p.get("end", 0)]
    added = 0
    for candidate in sorted(incoming, key=lambda p: (p.get("start", 0), p.get("end", 0))):
        start, end = candidate.get("start"), candidate.get("end")
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
            continue
        if start >= end or not str(candidate.get("title", "")).strip():
            continue
        if any(p["start"] == start and p["title"] == candidate["title"] for p in merged):
            continue
        if any(p["start"] < end and p["end"] > start for p in merged):
            continue
        merged.append(dict(candidate))
        added += 1
    merged.sort(key=lambda p: (p["start"], p["end"]))
    return merged, added


def fetch_feed(url: str = FEED_URL, timeout: int = 120) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/gzip, application/xml, */*"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = response.read()
    if payload[:2] == b"\x1f\x8b":
        payload = gzip.decompress(payload)
    if not payload.lstrip().startswith(b"<?xml") and b"<tv" not in payload[:4096]:
        raise ValueError("La fuente no ha devuelto un documento XMLTV reconocible")
    return payload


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
                "ok": bool(matches),
                "count": channels_with_data,
                "matched": len(set(matches.values())),
                "added_programmes": added_programmes,
            })
        except Exception as exc:
            print(f"{provider_name} no disponible; se conserva el resto de fuentes: {type(exc).__name__}: {exc}")
            provider_stats.append({"name": provider_name, "ok": False, "count": 0, "matched": 0, "added_programmes": 0})

    guide["channels"].sort(key=lambda c: next((i for i, item in enumerate(catalog) if item["name"] == c.get("name")), 999))
    matched_indices = set(guide.get("matched", []))
    matched_indices.update(matched_all)
    guide["matched"] = sorted(matched_indices)

    health = guide.setdefault("health", [])
    health[:] = [item for item in health if item.get("name") not in {name for name, _ in FEEDS}]
    health.extend(provider_stats)

    # Do not advance the global timestamp just because a secondary feed was
    # reachable; refresh.py owns the guide's main update timestamp.
    temporary = guide_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(guide, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(guide_path)
    return {
        "matched_channels": len(set(matches.values())),
        "channels_with_programmes": channels_with_data,
        "new_channels": added_channels,
        "added_programmes": added_programmes,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--url", default=FEED_URL)
    args = parser.parse_args()
    try:
        stats = augment(args.package)
        print("Teleonline EPG:", json.dumps(stats, ensure_ascii=False))
    except Exception as exc:
        # A secondary provider must never prevent publication of a valid
        # primary guide or replace it with an empty/invalid snapshot.
        print(f"Teleonline EPG no disponible; se conserva la guía primaria: {type(exc).__name__}: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

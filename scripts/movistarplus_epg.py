#!/usr/bin/env python3
"""Supplement Áurea's guide from the public Movistar Plus XMLTV build.

The upstream project publishes a daily guide under the Unlicense. We only
import explicitly mapped sports channels and discard channel-identification
placeholders (not actual programme titles). Existing events always win.
"""
from __future__ import annotations

import argparse
import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SOURCE_URL = "https://raw.githubusercontent.com/raulfdeztdo/epg/main/guide.xml"
USER_AGENT = "Mozilla/5.0 (compatible; AureaTV-EPG/1.0)"

# Exact site_id values from the upstream Movistar Plus channel catalogue,
# mapped to positions in Áurea's 50-channel channels.json.
CHANNEL_MAP = {
    "mliga": 13, "mlig1": 14, "mlig2": 15, "mlig3": 16,
    "mligs": 19, "mligs2": 20, "mligs3": 21,
    "daznli": 24, "daznl2": 25,
    "chapio": 29, "chap1": 30, "chap2": 31, "chap3": 32, "chap4": 33,
    "m1sd": 42, "m2sd": 43, "dazn3": 44, "dazn4": 45, "mvf1": 46,
}

FILLER_TITLES = {
    "M+ LALIGA 2", "M+ LALIGA 3", "M+ LALIGA 4",
    "LALIGA TV HYPERMOTION", "LALIGA TV HYPERMOTION 2",
    "LALIGA TV HYPERMOTION 3", "DAZN LALIGA", "DAZN LALIGA 2",
    "M+ LIGA DE CAMPEONES 2", "M+ LIGA DE CAMPEONES 3",
    "M+ LIGA DE CAMPEONES 4", "M+ LIGA DE CAMPEONES 5",
    "DISFRUTA DE DAZN EN MOVISTAR PLUS",
}


def parse_xmltv_time(value: str | None) -> int | None:
    if not value:
        return None
    raw = value.strip()
    for fmt in ("%Y%m%d%H%M%S %z", "%Y%m%d%H%M %z", "%Y%m%d%H%M%S", "%Y%m%d%H%M"):
        try:
            parsed = datetime.strptime(raw, fmt)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return int(parsed.timestamp() * 1000)
        except ValueError:
            pass
    return None


def normalize(value: str) -> str:
    return " ".join((value or "").split()).casefold()


def parse_programme(node: ET.Element, channel_name: str, window_start: int, window_end: int) -> dict | None:
    title_node = node.find("title")
    title = " ".join((title_node.text or "").split()) if title_node is not None else ""
    if not title:
        return None
    if normalize(title) == normalize(channel_name) or normalize(title).upper() in FILLER_TITLES:
        return None
    if normalize(title) == "disfruta de dazn en movistar plus":
        return None

    start = parse_xmltv_time(node.get("start"))
    end = parse_xmltv_time(node.get("stop"))
    if start is None or end is None or start >= end:
        return None
    if end <= window_start or start >= window_end:
        return None

    result: dict[str, Any] = {"start": start, "end": end, "title": title}
    description_node = node.find("desc")
    description = " ".join((description_node.text or "").split()) if description_node is not None else ""
    if description:
        result["description"] = description[:850]
    category_nodes = node.findall("category")
    categories = [category.text.strip() for category in category_nodes if category.text and category.text.strip()]
    if categories:
        result["genre"] = " | ".join(categories)[:65]
    return result


def merge_programmes(existing: list[dict], incoming: list[dict]) -> tuple[list[dict], int]:
    merged = [
        dict(p) for p in existing
        if p.get("title") and isinstance(p.get("start"), (int, float))
        and isinstance(p.get("end"), (int, float)) and p["start"] < p["end"]
    ]
    added = 0
    for candidate in sorted(incoming, key=lambda p: (p["start"], p["end"], p["title"])):
        if any(p["start"] == candidate["start"] and p["title"] == candidate["title"] for p in merged):
            continue
        if any(p["start"] < candidate["end"] and p["end"] > candidate["start"] for p in merged):
            continue
        merged.append(dict(candidate))
        added += 1
    merged.sort(key=lambda p: (p["start"], p["end"]))
    return merged, added


def download_xml() -> bytes:
    request = urllib.request.Request(
        SOURCE_URL, headers={"User-Agent": USER_AGENT, "Accept": "application/xml,text/xml,*/*"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        payload = response.read()
    if not payload.lstrip().startswith(b"<?xml") and b"<tv" not in payload[:500]:
        raise ValueError("La fuente no devolvió un documento XMLTV")
    return payload


def augment(package_dir: Path, payload: bytes | None = None) -> dict:
    package_dir = package_dir.resolve()
    guide_path = package_dir / "dist" / "guide.json"
    catalog_path = package_dir / "channels.json"
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    root = ET.fromstring(payload if payload is not None else download_xml())

    now = datetime.now(timezone.utc)
    now_ms = int(now.timestamp() * 1000)
    window_start = now_ms - 6 * 60 * 60 * 1000
    window_end = int((now + timedelta(days=3)).timestamp() * 1000)

    source_channels = {
        node.get("id"): " ".join((node.findtext("display-name") or "").split())
        for node in root.findall("channel")
    }
    programmes: dict[int, list[dict]] = {}
    mapped_found = 0
    for channel_id, index in CHANNEL_MAP.items():
        channel_name = source_channels.get(channel_id)
        if not channel_name:
            continue
        mapped_found += 1
        items = []
        for node in root.findall(f'programme[@channel="{channel_id}"]'):
            item = parse_programme(node, channel_name, window_start, window_end)
            if item:
                items.append(item)
        if items:
            programmes[index] = items

    by_name = {channel.get("name"): channel for channel in guide.get("channels", [])}
    added_programmes = 0
    channels_with_data = 0
    matched_indices = set()
    for index, incoming in programmes.items():
        if index >= len(catalog):
            continue
        name = catalog[index]["name"]
        current = by_name.get(name)
        if current is None:
            current = {"name": name, "source": 5, "updated": now_ms, "shows": []}
            guide.setdefault("channels", []).append(current)
            by_name[name] = current
        merged, added = merge_programmes(current.get("shows", []), incoming)
        current["shows"] = merged
        if added:
            current["updated"] = now_ms
            added_programmes += added
        if merged:
            channels_with_data += 1
            matched_indices.add(index)

    guide["channels"].sort(
        key=lambda channel: next(
            (i for i, item in enumerate(catalog) if item["name"] == channel.get("name")),
            999,
        )
    )
    guide["matched"] = sorted(set(guide.get("matched", [])) | matched_indices)
    health = guide.setdefault("health", [])
    health[:] = [item for item in health if item.get("name") != "Movistar Plus EPG"]
    health.append({
        "name": "Movistar Plus EPG",
        "ok": True,
        "catalog_channels": mapped_found,
        "channels_with_programmes": channels_with_data,
        "added_programmes": added_programmes,
    })
    temp = guide_path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(guide, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temp.replace(guide_path)
    return {
        "catalog_channels": mapped_found,
        "channels_with_programmes": channels_with_data,
        "added_programmes": added_programmes,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    try:
        stats = augment(args.package)
        print("Movistar Plus EPG:", json.dumps(stats, ensure_ascii=False))
    except Exception as exc:
        print(f"Movistar Plus EPG no disponible; se conserva el resto de la guía: {type(exc).__name__}: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

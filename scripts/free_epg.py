#!/usr/bin/env python3
"""Supplement Áurea with the public FreeEPG Spain XMLTV feed.

Only exact, unambiguous channel display-name/alias matches are imported.
Existing guide entries take priority and overlapping programmes are discarded.
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import re
import sys
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    from scripts.augment_epg import merge_programmes
    from scripts.epg_health import record_source_check, urlopen_with_retry
    from scripts.movistarplus_epg import parse_xmltv_time
except ModuleNotFoundError:
    from augment_epg import merge_programmes
    from epg_health import record_source_check, urlopen_with_retry
    from movistarplus_epg import parse_xmltv_time

FEED_URL = "https://www.free-epg.de/api/epg/es.xml.gz"
USER_AGENT = "AureaTV-EPG/1.0 (+https://github.com/nisansi/aurea-tv)"
MAX_COMPRESSED_BYTES = 30 * 1024 * 1024
MAX_XML_BYTES = 100 * 1024 * 1024
MAX_PROGRAMME_DURATION_MS = 24 * 60 * 60 * 1000
# This upstream ID is currently labelled DAZN MotoGP but its XMLTV rows contain
# general terrestrial entertainment listings. Keep it unmapped until verified.
EXCLUDED_CHANNEL_IDS = {
    "daznmotogp.es": "El feed entrega programación general no relacionada con MotoGP",
}
# Legacy XMLTV display names verified against actual 2026/27 match listings.
# These aliases are deliberately explicit; similar channel names are not inferred.
VERIFIED_NAME_ALIASES = {
    "M+ LaLiga 1": ("M+ LaLigaTV",),
    "M+ LaLiga HyperMotion 1": ("LaLiga SmartbankTV",),
    "M+ LaLiga HyperMotion 2": ("LaLiga SmartbankTV 2",),
    "M+ LaLiga 2": ("M+ LaLigaTV 2",),
    "M+ LaLiga 3": ("M+ LaLigaTV 3",),
}
PLACEHOLDERS = {
    "fueradeemision", "sinsenal", "sinprogramacion", "programacionnodisponible",
    "informaciondelcanal", "publicidad", "continuidad", "nop disponible",
    "nodisponible", "disfrutadedaznenmovistarplus",
    "laligatvhypermotion", "laligatvhypermotion2",
}


def normalize_name(value: str) -> str:
    value = " ".join((value or "").split())
    # FreeEPG labels Spanish stations as "ES - <display-name>".
    # Strip only this exact provider country prefix, never channel-name words.
    value = re.sub(r"^(?:ES|ESP)\s*[-:|]\s*", "", value, flags=re.I)
    value = re.sub(r"\s+(?:HD|SD)$", "", value, flags=re.I)
    value = unicodedata.normalize("NFKD", value).casefold()
    return "".join(char for char in value if not unicodedata.combining(char) and char.isalnum())


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def build_catalog_lookup(catalog: list[dict[str, Any]]) -> dict[str, set[int]]:
    """Resolve exact normalized names and aliases; preserve ambiguity instead of guessing."""
    lookup: dict[str, set[int]] = {}
    for index, channel in enumerate(catalog):
        aliases = channel.get("aliases", [])
        candidates = [channel.get("name", "")]
        if isinstance(aliases, list):
            candidates.extend(alias for alias in aliases if isinstance(alias, str))
        candidates.extend(VERIFIED_NAME_ALIASES.get(str(channel.get("name", "")), ()))
        for candidate in candidates:
            key = normalize_name(candidate)
            if key:
                lookup.setdefault(key, set()).add(index)
    return lookup


def parse_feed(
    payload: bytes,
    catalog: list[dict[str, Any]],
    window_start: int,
    window_end: int,
    now_ms: int | None = None,
) -> tuple[dict[int, list[dict]], list[dict], dict[str, Any]]:
    """Map XMLTV channels by exact display name and parse valid schedule rows."""
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000) if now_ms is None else now_ms
    root = ET.fromstring(payload)
    if local_name(root.tag) != "tv":
        raise ValueError("FreeEPG no ha devuelto XMLTV (raíz distinta de <tv>)")

    lookup = build_catalog_lookup(catalog)
    mapped_ids: dict[str, int] = {}
    display_by_id: dict[str, str] = {}
    diagnostics_by_index: dict[int, list[str]] = {}
    excluded_by_index: dict[int, list[str]] = {}
    excluded_channel_ids: dict[str, str] = {}
    unmatched_sports_channels: dict[str, dict[str, Any]] = {}
    sports_tokens = ("laliga", "hypermotion", "smartbank", "campeones", "dazn",
                     "motogp", "primera", "federacion", "baloncesto", "basket")
    identity_mismatches = 0
    for node in root:
        if local_name(node.tag) != "channel":
            continue
        channel_id = str(node.attrib.get("id", "")).strip()
        if not channel_id:
            continue
        excluded_reason = EXCLUDED_CHANNEL_IDS.get(channel_id.casefold())
        if excluded_reason:
            excluded_channel_ids[channel_id] = excluded_reason
            excluded_matches: set[int] = set()
            for display_node in node:
                if local_name(display_node.tag) == "display-name":
                    display = " ".join("".join(display_node.itertext()).split())
                    excluded_matches.update(lookup.get(normalize_name(display), set()))
            if len(excluded_matches) == 1:
                excluded_index = next(iter(excluded_matches))
                excluded_by_index.setdefault(excluded_index, []).append(channel_id)
            continue
        matched: set[int] = set()
        matched_display: list[str] = []
        sports_display: list[str] = []
        for display_node in node:
            if local_name(display_node.tag) != "display-name":
                continue
            display = " ".join("".join(display_node.itertext()).split())
            normalized_display = normalize_name(display)
            if any(token in normalized_display for token in sports_tokens):
                sports_display.append(display)
            indices = lookup.get(normalized_display, set())
            if len(indices) == 1:
                matched.update(indices)
                matched_display.append(display)
            elif len(indices) > 1:
                identity_mismatches += 1
        if len(matched) != 1:
            if len(matched) > 1:
                identity_mismatches += 1
            elif sports_display:
                unmatched_sports_channels[channel_id] = {
                    "source_id": channel_id,
                    "display_name": sports_display[0],
                    "programme_rows": 0,
                    "current_or_upcoming_rows": 0,
                    "sample_titles": [],
                }
            continue
        index = next(iter(matched))
        if channel_id in mapped_ids and mapped_ids[channel_id] != index:
            mapped_ids.pop(channel_id, None)
            display_by_id.pop(channel_id, None)
            identity_mismatches += 1
            continue
        mapped_ids[channel_id] = index
        display_by_id[channel_id] = matched_display[0] if matched_display else catalog[index]["name"]
        diagnostics_by_index.setdefault(index, []).append(channel_id)

    incoming: dict[int, list[dict]] = {}
    parsed = 0
    discarded: Counter[str] = Counter()
    for node in root:
        if local_name(node.tag) != "programme":
            continue
        channel_id = str(node.attrib.get("channel", "")).strip()
        index = mapped_ids.get(channel_id)
        if index is None:
            if channel_id in unmatched_sports_channels:
                diagnostic = unmatched_sports_channels[channel_id]
                diagnostic["programme_rows"] += 1
                title_node = next((child for child in node if local_name(child.tag) == "title"), None)
                sample_title = " ".join("".join(title_node.itertext()).split()) if title_node is not None else ""
                if sample_title and len(diagnostic["sample_titles"]) < 10 and sample_title not in diagnostic["sample_titles"]:
                    diagnostic["sample_titles"].append(sample_title[:120])
                start = parse_xmltv_time(node.attrib.get("start"))
                end = parse_xmltv_time(node.attrib.get("stop"))
                if start is not None and end is not None and start < end and end > now_ms and start < window_end:
                    diagnostic["current_or_upcoming_rows"] += 1
            discarded["excluded_channel" if channel_id in excluded_channel_ids else "unmapped_channel"] += 1
            continue
        title_node = next((child for child in node if local_name(child.tag) == "title"), None)
        title = " ".join("".join(title_node.itertext()).split()) if title_node is not None else ""
        if not title:
            discarded["empty_title"] += 1
            continue
        normalized_title = normalize_name(title)
        channel_name = str(catalog[index].get("name", display_by_id.get(channel_id, "")))
        if (
            normalized_title == normalize_name(channel_name)
            or normalized_title == normalize_name(display_by_id.get(channel_id, ""))
            or normalized_title in PLACEHOLDERS
            or normalized_title.startswith("disfrutadedazn")
            or normalized_title.startswith("proximopartido")
        ):
            discarded["placeholder"] += 1
            continue

        start = parse_xmltv_time(node.attrib.get("start"))
        end = parse_xmltv_time(node.attrib.get("stop"))
        if start is None or end is None or start >= end or end - start > MAX_PROGRAMME_DURATION_MS:
            discarded["invalid_interval"] += 1
            continue
        if end <= window_start or start >= window_end:
            discarded["outside_window"] += 1
            continue

        event = {"start": start, "end": end, "title": title}
        description_node = next((child for child in node if local_name(child.tag) == "desc"), None)
        description = " ".join("".join(description_node.itertext()).split()) if description_node is not None else ""
        if description:
            event["description"] = description[:850]
        incoming.setdefault(index, []).append(event)
        parsed += 1

    for events in incoming.values():
        events.sort(key=lambda item: (item["start"], item["end"], item["title"]))

    channel_diagnostics = []
    for index, channel in enumerate(catalog):
        ids = sorted(diagnostics_by_index.get(index, []))
        excluded_ids = sorted(excluded_by_index.get(index, []))
        valid_events = sum(
            1 for event in incoming.get(index, [])
            if isinstance(event.get("end"), (int, float)) and event["end"] > now_ms
        )
        channel_diagnostics.append({
            "channel": channel.get("name", f"channel-{index}"),
            "source_ids": ids + excluded_ids,
            "valid_events": valid_events,
            "status": (
                "has_valid_events" if valid_events else
                "mapped_no_programmes" if ids else
                "excluded_unverified_source" if excluded_ids else "no_source_mapping"
            ),
        })

    stats = {
        "source_channels_mapped": len(mapped_ids),
        "verified_aliases_enabled": sum(len(values) for values in VERIFIED_NAME_ALIASES.values()),
        "channels_with_programmes": sum(1 for events in incoming.values() if any(e["end"] > now_ms for e in events)),
        "parsed_programmes": parsed,
        "identity_mismatches": identity_mismatches,
        "excluded_channel_ids": excluded_channel_ids,
        "unmatched_sports_channels": sorted(
            unmatched_sports_channels.values(), key=lambda item: item["display_name"].casefold()
        ),
        "discarded": dict(discarded),
    }
    return incoming, channel_diagnostics, stats


def read_feed(path: Path) -> bytes:
    raw = path.read_bytes()
    if len(raw) > MAX_COMPRESSED_BYTES:
        raise ValueError("La descarga FreeEPG supera el límite comprimido permitido")
    if raw[:2] == b"\x1f\x8b":
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            payload = stream.read(MAX_XML_BYTES + 1)
        if len(payload) > MAX_XML_BYTES:
            raise ValueError("El XML FreeEPG supera el límite de tamaño permitido")
    else:
        payload = raw
    if not payload.lstrip().startswith(b"<?xml") and b"<tv" not in payload[:4096]:
        raise ValueError("La fuente FreeEPG no ha devuelto XMLTV reconocible")
    return payload


def augment(package_dir: Path, xml_path: Path, now: datetime | None = None) -> dict[str, Any]:
    package_dir = package_dir.resolve()
    guide_path = package_dir / "dist" / "guide.json"
    catalog_path = package_dir / "channels.json"
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc) if now is None else now.astimezone(timezone.utc)
    now_ms = int(now.timestamp() * 1000)
    window_start = now_ms - 6 * 60 * 60 * 1000
    window_end = int((now + timedelta(days=7)).timestamp() * 1000)

    payload = read_feed(xml_path)
    incoming, channel_diagnostics, stats = parse_feed(
        payload, catalog, window_start, window_end, now_ms=now_ms
    )
    if stats["channels_with_programmes"] == 0:
        raise ValueError(
            "FreeEPG no contiene programación actual o futura para canales verificados; "
            "no se importará ni se marcará como éxito"
        )
    by_name = {channel.get("name"): channel for channel in guide.get("channels", [])}
    added_programmes = 0
    matched_indices = set()

    for index, events in incoming.items():
        name = catalog[index]["name"]
        current = by_name.get(name)
        if current is None:
            current = {"name": name, "source": 6, "updated": now_ms, "shows": []}
            guide.setdefault("channels", []).append(current)
            by_name[name] = current
        merged, added = merge_programmes(current.get("shows", []), events)
        current["shows"] = merged
        if added:
            current["updated"] = now_ms
            added_programmes += added
        if any(event["end"] > now_ms for event in events):
            matched_indices.add(index)

    guide["channels"].sort(
        key=lambda channel: next(
            (i for i, item in enumerate(catalog) if item["name"] == channel.get("name")),
            999,
        )
    )
    guide["matched"] = sorted(set(guide.get("matched", [])) | matched_indices)
    health = guide.setdefault("health", [])
    health[:] = [item for item in health if item.get("name") != "FreeEPG España"]
    active_unmatched_sports = [
        item for item in stats["unmatched_sports_channels"]
        if item.get("current_or_upcoming_rows", 0) > 0
        and not re.match(r"^ES\\s*[-:]\\s*LALIGA\\s*-", str(item.get("display_name", "")), flags=re.I)
    ]
    degraded = bool(stats["identity_mismatches"] or active_unmatched_sports)
    health.append({
        "name": "FreeEPG España",
        "ok": True,
        "degraded": degraded,
        "unmatched_active_sports_channels": active_unmatched_sports,
        "request_ok": True,
        "coverage_ok": bool(stats["channels_with_programmes"]),
        "channels_with_programmes": stats["channels_with_programmes"],
        "source_channels_mapped": stats["source_channels_mapped"],
        "verified_aliases_enabled": stats["verified_aliases_enabled"],
        "parsed_programmes": stats["parsed_programmes"],
        "added_programmes": added_programmes,
        "identity_mismatches": stats["identity_mismatches"],
        "excluded_channel_ids": stats["excluded_channel_ids"],
        "unmatched_sports_channels": stats["unmatched_sports_channels"],
        "discarded": stats["discarded"],
        "channel_diagnostics": channel_diagnostics,
    })

    temporary = guide_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(guide, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(guide_path)
    return {
        **stats,
        "added_programmes": added_programmes,
        "coverage_ok": bool(stats["channels_with_programmes"]),
        "degraded": degraded,
        "unmatched_active_sports_channels": active_unmatched_sports,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--xml", type=Path, required=True)
    args = parser.parse_args()
    try:
        stats = augment(args.package, args.xml)
        print("FreeEPG España:", json.dumps(stats, ensure_ascii=False))
        record_source_check(args.package, "FreeEPG España", True)
    except Exception as exc:
        print(f"FreeEPG España no disponible; se conserva el resto de la guía: {type(exc).__name__}: {exc}")
        record_source_check(args.package, "FreeEPG España", False, str(exc))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

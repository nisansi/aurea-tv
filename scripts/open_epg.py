#!/usr/bin/env python3
"""Merge the daily Open-EPG Spain XMLTV feed into Áurea's guide.

Only explicitly verified Open-EPG channel IDs are mapped. Existing guide
entries have priority, overlaps are not replaced, and placeholder titles are
ignored. The workflow downloads and caches the feed at most once per Madrid day.
"""
from __future__ import annotations

import argparse
import gzip
import json
try:
    from scripts.epg_health import record_source_check
except ModuleNotFoundError:
    from epg_health import record_source_check
import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

LOOKAHEAD_DAYS = 7

# IDs are listed in Open-EPG's public Spain channel index:
# https://www.open-epg.com/merged/spain.xml.txt
# Values are stable positions in channels.json; six secondary basketball signals are appended at indices 50–55.
CHANNEL_MAP = {
    "DAZN1.es": 42, "DAZN2.es": 43, "DAZN3.es": 44, "DAZN4.es": 45,
    "DAZNBaloncesto.es": 48, "DAZNF1.es": 46, "DAZNFormula1.es": 46,
    "DAZNLALIGA.es": 24, "DAZNLALIGA2.es": 25,
    "LaLigaTVHypermotion.es": 19, "LaLigaTVHypermotion2.es": 20,
    "LaLigaTVHypermotion3.es": 21,
    "MPlusLaLiga2.es": 14, "MPlusLALIGA3.es": 15, "MPlusLALIGA4.es": 16,
    "MovistarLaLiga.es": 13, "MPlusLALIGATV.es": 13,
    "MPlusLigaDeCampeones.es": 29,
    "MPlusLigaDeCampeones2.es": 30, "MPlusLigaDeCampeones3.es": 31,
    "MPlusLigaDeCampeones4.es": 32, "MPlusLigaDeCampeones5.es": 33,
    "MPlusLigaDeCampeones8.es": 36, "MPlusLigaDeCampeones9.es": 37,
    "MPlusLigaDeCampeones10.es": 38,
    "PrimeraFederacion.es": 39,
    "DAZNBaloncesto2.es": 50, "DAZNBaloncesto3.es": 51,
    "MPlusBaloncesto3.es": 53, "MPlusBaloncesto4.es": 54, "MPlusBaloncesto5.es": 55,
}
FILLERS = {
    "loop", "dazn", "disfruta de dazn en movistar plus",
    "sin programacion", "programacion no disponible",
    "informacion del canal", "proximo partido",
    "emision no disponible", "fuera de emision",
    "sin emision", "sin senal", "no hay emision",
    "canal no disponible", "no disponible",
    "en mantenimiento", "emision en pruebas",
}


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", " ".join((value or "").split()).casefold())
    return "".join(ch for ch in value if not unicodedata.combining(ch))


def normalize_id(value: str) -> str:
    return "".join(ch for ch in normalize(value) if ch.isalnum())


def normalize_channel_label(value: str) -> str:
    """Normalize provider programme labels to detect channel-name placeholders."""
    label = normalize(value).removesuffix(".es")
    tokens = re.findall(r"[a-z0-9]+", label)
    # Providers sometimes omit Spanish articles in the generic programme title.
    return "".join(token for token in tokens if token not in {"de", "del", "la", "el", "los", "las"})


# Normalized lookup for the exact provider IDs above; keep CHANNEL_MAP as source of truth.
NORMALIZED_CHANNEL_MAP = {normalize_id(channel_id): index for channel_id, index in CHANNEL_MAP.items()}


# Open-EPG's public Spain index uses these explicit ID/display-name pairs.
# They are not string-derived aliases: each exact pair is verified in the provider index.
VERIFIED_DISPLAY_NAMES = {
    "MPlusLaLiga2.es": "M+ LaLiga 2.es",
    "MPlusLALIGA3.es": "M+ LALIGA 3.es",
    "MPlusLALIGA4.es": "M+ LALIGA 4.es",
    "MPlusLALIGATV.es": "M+ LALIGA.es",
    "MPlusLigaDeCampeones.es": "M+ Liga de Campeones.es",
    "MPlusLigaDeCampeones2.es": "M+ Liga de Campeones 2.es",
    "MPlusLigaDeCampeones3.es": "M+ Liga de Campeones 3.es",
    "MPlusLigaDeCampeones4.es": "M+ Liga de Campeones 4.es",
    "MPlusLigaDeCampeones5.es": "M+ Liga de Campeones 5.es",
    "MPlusLigaDeCampeones8.es": "M+ Liga de Campeones 8.es",
    "MPlusLigaDeCampeones9.es": "M+ Liga de Campeones 9.es",
    "MPlusLigaDeCampeones10.es": "M+ Liga de Campeones 10.es",
    # Exact ID/display-name pairs observed in the validated 2026-12-30 XMLTV feed.
    "MPlusBaloncesto3.es": "M+ Baloncesto 3.es",
    "MPlusBaloncesto4.es": "M+ Baloncesto 4.es",
    "MPlusBaloncesto5.es": "M+ Baloncesto 5.es",
}
NORMALIZED_VERIFIED_DISPLAY_NAMES = {
    normalize_id(channel_id): normalize_id(display_name)
    for channel_id, display_name in VERIFIED_DISPLAY_NAMES.items()
}


def parse_xmltv_time(value: str | None) -> int | None:
    """Parse XMLTV timestamps with explicit UTC offsets; offset-less values are UTC."""
    if not isinstance(value, str) or not value.strip():
        return None
    match = re.fullmatch(r"(\d{14})(?:\s*([+-]\d{4}|Z))?", value.strip())
    if not match:
        return None
    stamp, offset = match.groups()
    try:
        if offset:
            parsed = datetime.strptime(
                f"{stamp} {'+0000' if offset == 'Z' else offset}", "%Y%m%d%H%M%S %z"
            )
        else:
            parsed = datetime.strptime(stamp, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
        return int(parsed.timestamp() * 1000)
    except ValueError:
        return None


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def child_text(node: ET.Element, name: str) -> str:
    for child in node:
        if local_name(child.tag) == name:
            return " ".join("".join(child.itertext()).split())
    return ""


def merge(existing: list[dict], incoming: list[dict]) -> tuple[list[dict], int]:
    result = [
        dict(item) for item in existing
        if isinstance(item.get("start"), (int, float))
        and isinstance(item.get("end"), (int, float))
        and item["start"] < item["end"] and str(item.get("title", "")).strip()
    ]
    added = 0
    for candidate in sorted(incoming, key=lambda item: (item["start"], item["end"])):
        key = normalize(candidate["title"])
        if any(item["start"] == candidate["start"] and normalize(item["title"]) == key for item in result):
            continue
        if any(item["start"] < candidate["end"] and item["end"] > candidate["start"] for item in result):
            continue
        result.append(dict(candidate))
        added += 1
    result.sort(key=lambda item: (item["start"], item["end"]))
    return result, added


MAX_COMPRESSED_BYTES = 30 * 1024 * 1024
MAX_XML_BYTES = 100 * 1024 * 1024


def load_xml(path: Path) -> bytes:
    """Read XMLTV with compressed and expanded size limits."""
    raw = path.read_bytes()
    if len(raw) > MAX_COMPRESSED_BYTES:
        raise ValueError("Open-EPG supera el límite de descarga comprimida")
    if raw[:2] == bytes((31, 139)):
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            payload = stream.read(MAX_XML_BYTES + 1)
        if len(payload) > MAX_XML_BYTES:
            raise ValueError("Open-EPG supera el límite XML descomprimido")
        raw = payload
    elif len(raw) > MAX_XML_BYTES:
        raise ValueError("Open-EPG supera el límite XML permitido")
    if not raw.lstrip().startswith(b"<?xml") and b"<tv" not in raw[:4096]:
        raise ValueError("La descarga no es un XMLTV reconocible")
    return raw


def parse_feed(xml: bytes, window_start: int, window_end: int) -> tuple[dict[int, list[dict]], dict[str, Any]]:
    root = ET.fromstring(xml)
    if local_name(root.tag) != "tv":
        raise ValueError("El documento no contiene la raíz XMLTV <tv>")

    channel_names: dict[str, str] = {}
    for node in root:
        if local_name(node.tag) == "channel":
            channel_id = str(node.attrib.get("id", "")).strip()
            if channel_id:
                channel_names[channel_id] = child_text(node, "display-name")

    mapped: dict[str, int] = {}
    identity_mismatches = 0
    identity_mismatch_channels: list[dict[str, str]] = []
    unmatched_sports_channels: dict[str, dict[str, Any]] = {}
    sports_tokens = (
        "laliga", "hypermotion", "campeones", "dazn", "motogp",
        "primera", "federacion", "baloncesto", "basket", "deportes",
    )
    for channel_id, display_name in channel_names.items():
        index = NORMALIZED_CHANNEL_MAP.get(normalize_id(channel_id))
        if index is None:
            display_key = normalize_id(display_name)
            if any(token in display_key for token in sports_tokens):
                unmatched_sports_channels[channel_id] = {
                    "source_id": channel_id,
                    "display_name": display_name,
                    "programme_rows": 0,
                    "current_or_upcoming_rows": 0,
                    "sample_titles": [],
                }
            continue
        # Most IDs must match their display-name after normalization.
        # The provider's public Spain index documents a small set of explicit
        # M+ aliases whose labels cannot be derived safely from their IDs.
        expected_display = NORMALIZED_VERIFIED_DISPLAY_NAMES.get(normalize_id(channel_id))
        display_key = normalize_id(display_name)
        identity_ok = bool(display_name) and (
            normalize_id(channel_id) == display_key
            or (expected_display is not None and display_key == expected_display)
        )
        if not identity_ok:
            identity_mismatches += 1
            identity_mismatch_channels.append({
                "source_id": channel_id,
                "display_name": display_name,
            })
            continue
        mapped[channel_id] = index

    programmes: dict[int, dict[tuple[int, str], dict]] = {}
    discarded = {"placeholder": 0, "invalid": 0, "outside_window": 0}

    for node in root:
        if local_name(node.tag) != "programme":
            continue
        channel_id = str(node.attrib.get("channel", "")).strip()
        index = mapped.get(channel_id)
        if index is None:
            diagnostic = unmatched_sports_channels.get(channel_id)
            if diagnostic is not None:
                diagnostic["programme_rows"] += 1
                title = child_text(node, "title")
                if title and len(diagnostic["sample_titles"]) < 10 and title not in diagnostic["sample_titles"]:
                    diagnostic["sample_titles"].append(title[:120])
                start = parse_xmltv_time(node.attrib.get("start"))
                end = parse_xmltv_time(node.attrib.get("stop"))
                if start is not None and end is not None and start < end and end > window_start and start < window_end:
                    diagnostic["current_or_upcoming_rows"] += 1
            continue
        title = child_text(node, "title")
        start = parse_xmltv_time(node.attrib.get("start"))
        end = parse_xmltv_time(node.attrib.get("stop"))
        if not title or start is None or end is None or start >= end or end - start > 18 * 60 * 60 * 1000:
            discarded["invalid"] += 1
            continue
        title_key = normalize(title)
        display = channel_names.get(channel_id, "")
        title_channel_key = normalize_channel_label(title)
        display_channel_key = normalize_channel_label(display)
        if (
            title_key in FILLERS
            or title_key == normalize(display)
            or normalize_id(title) == normalize_id(display)
            or title_key == normalize(display.removesuffix(".es"))
            or (title_channel_key and title_channel_key == display_channel_key)
        ):
            discarded["placeholder"] += 1
            continue
        if end <= window_start or start >= window_end:
            discarded["outside_window"] += 1
            continue

        item: dict[str, Any] = {"start": start, "end": end, "title": title}
        description = child_text(node, "desc")
        if description:
            item["description"] = description[:850]
        categories = [
            " ".join("".join(child.itertext()).split())
            for child in node if local_name(child.tag) == "category"
        ]
        categories = [label for label in categories if label]
        if categories:
            item["genre"] = " | ".join(categories[:3])[:65]
        programmes.setdefault(index, {}).setdefault((start, title_key), item)

    rows = {index: list(items.values()) for index, items in programmes.items()}
    stats = {
        "mapped_source_channels": len(mapped),
        "identity_mismatches": identity_mismatches,
        "identity_mismatch_channels": identity_mismatch_channels,
        "channels_with_programmes": len(rows),
        "programme_rows": sum(len(items) for items in rows.values()),
        "discarded": discarded,
        "mapped_ids": sorted(mapped),
        "unmatched_sports_channels": sorted(
            unmatched_sports_channels.values(),
            key=lambda item: (item["display_name"].casefold(), item["source_id"]),
        ),
    }
    return rows, stats


def build_channel_diagnostics(catalog: list[dict], mapped_ids: list[str],
                              incoming: dict[int, list[dict]], now_ms: int | None = None,
                              identity_mismatch_channels: list[dict[str, str]] | None = None) -> list[dict]:
    """Report Open-EPG mapping and usable listings across the full catalogue."""
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000) if now_ms is None else now_ms
    ids_by_index: dict[int, list[str]] = {}
    for channel_id in mapped_ids:
        index = NORMALIZED_CHANNEL_MAP.get(normalize_id(channel_id))
        if index is not None:
            ids_by_index.setdefault(index, []).append(channel_id)
    rejected_by_index: dict[int, list[str]] = {}
    for item in identity_mismatch_channels or []:
        channel_id = str(item.get("source_id", ""))
        index = NORMALIZED_CHANNEL_MAP.get(normalize_id(channel_id))
        if index is not None:
            rejected_by_index.setdefault(index, []).append(channel_id)
    result = []
    for index, channel in enumerate(catalog):
        ids = sorted(ids_by_index.get(index, []))
        rejected_ids = sorted(rejected_by_index.get(index, []))
        valid = sum(
            1 for programme in incoming.get(index, [])
            if isinstance(programme.get("end"), (int, float)) and programme["end"] > now_ms
        )
        result.append({
            "channel": channel.get("name", f"channel-{index}"),
            "source_ids": ids,
            "identity_mismatch_ids": rejected_ids,
            "valid_events": valid,
            "status": (
                "has_valid_events" if valid else
                "mapped_no_programmes" if ids else
                "identity_mismatch" if rejected_ids else "no_source_mapping"
            ),
        })
    return result

def augment(package_dir: Path, xml_path: Path, now: datetime | None = None) -> dict:
    package_dir = package_dir.resolve()
    guide_path = package_dir / "dist" / "guide.json"
    catalog_path = package_dir / "channels.json"
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    window_start = int((now - timedelta(hours=6)).timestamp() * 1000)
    window_end = int((now + timedelta(days=LOOKAHEAD_DAYS)).timestamp() * 1000)
    incoming, parsed = parse_feed(load_xml(xml_path), window_start, window_end)
    if parsed["programme_rows"] == 0:
        raise ValueError(
            "Open-EPG no contiene programación utilizable para los canales verificados "
            "en la ventana de siete días; no se importará ni se marcará como éxito"
        )
    channel_diagnostics = build_channel_diagnostics(
        catalog, parsed["mapped_ids"], incoming,
        now_ms=int(now.timestamp() * 1000),
        identity_mismatch_channels=parsed["identity_mismatch_channels"],
    )

    by_name = {channel.get("name"): channel for channel in guide.get("channels", [])}
    added = 0
    channels_with_data = 0
    new_channels = 0
    matched = set()

    for index, items in incoming.items():
        if index >= len(catalog) or not items:
            continue
        name = catalog[index].get("name")
        if not name:
            continue
        current = by_name.get(name)
        if current is None:
            current = {"name": name, "source": 6, "updated": int(now.timestamp() * 1000), "shows": []}
            guide.setdefault("channels", []).append(current)
            by_name[name] = current
            new_channels += 1
        merged, count = merge(current.get("shows", []), items)
        current["shows"] = merged
        if count:
            current["updated"] = int(now.timestamp() * 1000)
            added += count
        if merged:
            channels_with_data += 1
            matched.add(index)

    guide["channels"].sort(key=lambda channel: next(
        (i for i, item in enumerate(catalog) if item.get("name") == channel.get("name")), 999
    ))
    guide["matched"] = sorted(set(guide.get("matched", [])) | matched)
    health = guide.setdefault("health", [])
    health[:] = [item for item in health if item.get("name") != "Open-EPG Spain"]
    active_unmatched_sports = [
        item for item in parsed["unmatched_sports_channels"]
        if item.get("current_or_upcoming_rows", 0) > 0
        and not re.match(r"^ES\\s*[-:]\\s*LALIGA\\s*-", str(item.get("display_name", "")), flags=re.I)
    ]
    degraded = bool(parsed["identity_mismatches"] or active_unmatched_sports)
    health.append({
        "name": "Open-EPG Spain",
        "ok": True,
        "degraded": degraded,
        "unmatched_active_sports_channels": active_unmatched_sports,
        "window_days": LOOKAHEAD_DAYS,
        "request_ok": True,
        "coverage_ok": parsed["programme_rows"] > 0,
        "channels_with_programmes": parsed["channels_with_programmes"],
        "added_programmes": added,
        "source_channels_mapped": parsed["mapped_source_channels"],
        "identity_mismatches": parsed["identity_mismatches"],
        "identity_mismatch_channels": parsed["identity_mismatch_channels"],
        "unmatched_sports_channels": parsed["unmatched_sports_channels"],
        "parsed_programmes": parsed["programme_rows"],
        "discarded": parsed["discarded"],
        "channel_diagnostics": channel_diagnostics,
    })

    tmp = guide_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(guide, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(guide_path)
    return {
        **parsed,
        "channels_with_data_after_merge": channels_with_data,
        "new_channels": new_channels,
        "added_programmes": added,
        "window_days": LOOKAHEAD_DAYS,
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
    except Exception as exc:
        print(f"Open-EPG Spain no disponible; se conserva el resto de la guía: {type(exc).__name__}: {exc}")
        record_source_check(args.package, "Open-EPG Spain", False, str(exc))
        return 1
    print("Open-EPG Spain:", json.dumps(stats, ensure_ascii=False))
    record_source_check(args.package, "Open-EPG Spain", True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Supplement Áurea's XMLTV guide from Orange TV's public EPG endpoints.

Only explicitly mapped Orange channel IDs are accepted. Existing guide entries
have priority; overlapping events are never replaced or fabricated.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
try:
    from scripts.epg_health import record_source_check, read_response_limited, urlopen_with_retry
except ModuleNotFoundError:
    from epg_health import record_source_check, read_response_limited, urlopen_with_retry
import urllib.request
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

API_PROGRAM = "https://epg.orangetv.orange.es/epg/Smartphone_Android/1_PRO"
API_CHANNELS = (
    "https://pc.orangetv.orange.es/pc/api/rtv/v1/GetChannelList"
    "?bouquet_id=1&model_external_id=PC&filter_unsupported_channels=false&client=json"
)
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/143.0 Safari/537.36"
LOOKAHEAD_DAYS = 7

# Orange TV site_id values cross-checked against the provider's public channel
# catalogue. Indices are positions in Áurea's 56-channel channels.json.
CHANNEL_MAP = {
    "1010": 0, "1062": 1, "1011": 2, "1012": 3, "1013": 4,
    "1014": 5, "1032": 6, "1018": 7,
    "11013": 13, "11026": 14, "1057": 15, "1058": 16,
    "11083": 19, "11084": 20, "11085": 21,
    "11077": 24, "11080": 25,
    # Additional site_id values verified in iptv-org/epg's Orange TV channel catalogue.
    "1059": 17, "11046": 18,
    "11114": 22, "11115": 23,
    "11033": 26, "11290": 27, "11291": 28,
    "11229": 47,  # DAZN Moto GP
    "11230": 39,  # Primera Federación
    "11231": 48,  # DAZN Baloncesto (verified alias for DAZN ACB)
    "11232": 50,  # DAZN Baloncesto 2
    "11270": 51,  # DAZN Baloncesto 3
    "1023": 29, "1050": 30, "1051": 31, "1052": 32, "1053": 33,
    "1054": 34, "1055": 35, "1056": 36, "11036": 37, "1096": 38,
}


def parse_datetime(value: Any) -> int | None:
    if isinstance(value, (int, float)):
        number = float(value)
        return int(number if number > 10**12 else number * 1000)
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return int(parsed.timestamp() * 1000)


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


def request_json(url: str, timeout: int = 35) -> Any:
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urlopen_with_retry(request, timeout=timeout) as response:
        return json.loads(read_response_limited(response, 10 * 1024 * 1024).decode("utf-8-sig"))


SPORTS_CHANNEL_TERMS = (
    "dazn", "laliga", "hypermotion", "campeones", "primera federacion",
    "moto gp", "motogp", "baloncesto", "basket",
)


def get_channel_catalog() -> list[dict[str, str]]:
    """Return Orange's real provider IDs and display names without guessing aliases."""
    data = request_json(API_CHANNELS)
    response = data.get("response") if isinstance(data, dict) else None
    if not isinstance(response, list):
        raise ValueError("Orange TV no devolvió el catálogo de canales esperado")
    if not response:
        raise ValueError("Orange TV devolvió un catálogo vacío")
    channels = []
    for item in response:
        if not isinstance(item, dict):
            continue
        source_id = item.get("externalChannelId")
        name = " ".join(str(item.get("name") or "").split())
        if isinstance(source_id, bool) or not isinstance(source_id, (str, int)) or not name:
            continue
        source_id = str(source_id).strip()
        if not source_id:
            continue
        channels.append({"externalChannelId": source_id, "name": name})
    if not channels:
        raise ValueError("Orange TV devolvió un catálogo sin canales válidos")
    if not set(item["externalChannelId"] for item in channels).intersection(CHANNEL_MAP):
        raise ValueError("Orange TV devolvió un catálogo sin IDs previamente verificados")
    return channels


def get_channel_ids() -> set[str]:
    """Compatibility helper: return IDs from Orange's validated channel catalogue."""
    return {item["externalChannelId"] for item in get_channel_catalog()}


def normalize_channel_label(value: str) -> str:
    """Compare provider labels while ignoring accents, punctuation and common articles."""
    tokens = []
    for token in str(value or "").casefold().split():
        cleaned = "".join(
            char for char in unicodedata.normalize("NFKD", token)
            if char.isalnum() and not unicodedata.combining(char)
        )
        if cleaned and cleaned not in {"de", "del", "la", "el", "los", "las"}:
            tokens.append(cleaned)
    return "".join(tokens)


def find_unmapped_sports_channels(channel_catalog: list[dict[str, str]]) -> list[dict[str, Any]]:
    """List sports-like Orange channels not yet mapped; this diagnostic never imports them."""
    mapped_ids = set(CHANNEL_MAP)
    candidates = {}
    for item in channel_catalog:
        source_id = str(item.get("externalChannelId") or "").strip()
        name = " ".join(str(item.get("name") or "").split())
        if not source_id or not name or source_id in mapped_ids:
            continue
        normalized = normalize_channel_label(name)
        if any(normalize_channel_label(term) in normalized for term in SPORTS_CHANNEL_TERMS):
            candidates[source_id] = {
                "source_id": source_id,
                "display_name": name,
                "programme_rows": 0,
                "current_or_upcoming_rows": 0,
                "sample_titles": [],
            }
    return sorted(
        candidates.values(),
        key=lambda item: (item["display_name"].casefold(), item["source_id"]),
    )


def parse_programme(
    item: dict,
    window_start: int,
    window_end: int,
    channel_name: str | None = None,
) -> dict | None:
    title = str(item.get("name") or "").strip()
    start = parse_datetime(item.get("startDate"))
    end = parse_datetime(item.get("endDate"))
    if not title or start is None or end is None or start >= end:
        return None
    if end <= window_start or start >= window_end:
        return None
    description = str(item.get("description") or "").strip()
    title_key = normalize_channel_label(title)
    description_key = normalize_channel_label(description)

    # Do not publish a repeated channel label or Orange maintenance message.
    if channel_name and title_key == normalize_channel_label(channel_name):
        return None
    if any(marker in title_key or marker in description_key for marker in (
        "informacionpendientedeactualizacion",
        "programacionproximamentedisponible",
        "programacionpendientedeactualizacion",
        "programacionnodisponible",
    )):
        return None

    # Orange may expose a channel placeholder as a four-hour "programme".
    # It is not a real schedule entry and must never be shown as one.
    duration = end - start
    if duration >= 3 * 60 * 60 * 1000 and (
        description.casefold() == title.casefold()
        or description_key in {"informaciondelcanal", "informacioncanal", "channelinformation"}
    ):
        return None
    result = {"start": start, "end": end, "title": title}
    if description:
        result["description"] = description[:850]
    genres = item.get("genres")
    if isinstance(genres, list):
        labels = [str(g.get("name", "")).strip() for g in genres if isinstance(g, dict)]
        genre = " | ".join(x for x in labels if x)
        if genre:
            result["genre"] = genre[:65]
    return result


def collect_programmes(
    channel_ids: set[str],
    dates: list[date],
    window_start: int,
    window_end: int,
    unmatched_sports_channels: list[dict[str, Any]] | None = None,
    now_ms: int | None = None,
    channel_names: dict[str, str] | None = None,
) -> tuple[dict[int, list[dict]], int, int]:
    urls = [
        f"{API_PROGRAM}/{day:%Y%m%d}_8h_{segment}.json"
        for day in dates for segment in (1, 2, 3)
    ]
    collected: dict[int, dict[tuple[int, str], dict]] = {}
    candidate_by_id = {
        str(item.get("source_id")): item
        for item in (unmatched_sports_channels or [])
        if item.get("source_id")
    }
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000) if now_ms is None else now_ms
    successful_segments = 0
    failed_segments = 0

    def fetch(url: str) -> Any:
        return request_json(url)

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(fetch, url): url for url in urls}
        for future in concurrent.futures.as_completed(futures):
            url = futures[future]
            try:
                payload = future.result()
            except Exception as exc:
                failed_segments += 1
                print(f"Orange TV: segmento no disponible ({url.rsplit('/', 1)[-1]}): {type(exc).__name__}: {exc}")
                continue
            if not isinstance(payload, list):
                failed_segments += 1
                print(f"Orange TV: formato inesperado en {url.rsplit('/', 1)[-1]} ({type(payload).__name__})")
                continue
            successful_segments += 1
            for channel_data in payload:
                if not isinstance(channel_data, dict):
                    continue
                channel_id = str(channel_data.get("channelExternalId", ""))
                programmes = channel_data.get("programs")
                if not isinstance(programmes, list):
                    continue

                # Unmapped sports feeds are inspected for diagnostics only. Their
                # programmes never enter the guide until a separate verified map exists.
                candidate = candidate_by_id.get(channel_id)
                if candidate is not None:
                    display_key = normalize_channel_label(candidate.get("display_name", ""))
                    seen_titles = set(candidate["sample_titles"])
                    for item in programmes:
                        if not isinstance(item, dict):
                            continue
                        programme = parse_programme(item, window_start, window_end, candidate.get("display_name"))
                        if not programme:
                            continue
                        title = programme["title"]
                        if normalize_channel_label(title) == display_key:
                            continue
                        candidate["programme_rows"] += 1
                        if programme["end"] > now_ms:
                            candidate["current_or_upcoming_rows"] += 1
                        if title not in seen_titles and len(candidate["sample_titles"]) < 10:
                            candidate["sample_titles"].append(title)
                            seen_titles.add(title)
                    continue

                if channel_id not in channel_ids or channel_id not in CHANNEL_MAP:
                    continue
                index = CHANNEL_MAP[channel_id]
                target = collected.setdefault(index, {})
                for item in programmes:
                    if not isinstance(item, dict):
                        continue
                    programme = parse_programme(item, window_start, window_end, (channel_names or {}).get(channel_id))
                    if programme:
                        key = (programme["start"], programme["title"])
                        target.setdefault(key, programme)

    return {index: list(items.values()) for index, items in collected.items()}, successful_segments, failed_segments


def build_channel_diagnostics(catalog: list[dict], available_ids: set[str],
                              programmes: dict[int, list[dict]],
                              now_ms: int | None = None) -> list[dict]:
    """Report Orange's mapping and current/upcoming schedule state per channel."""
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000) if now_ms is None else now_ms
    ids_by_index: dict[int, list[str]] = {}
    for source_id, index in CHANNEL_MAP.items():
        if source_id in available_ids:
            ids_by_index.setdefault(index, []).append(source_id)
    result = []
    for index, channel in enumerate(catalog):
        ids = sorted(ids_by_index.get(index, []))
        valid = sum(
            1 for item in programmes.get(index, [])
            if isinstance(item.get("end"), (int, float)) and item["end"] > now_ms
        )
        result.append({
            "channel": channel.get("name", f"channel-{index}"),
            "source_ids": ids,
            "valid_events": valid,
            "status": (
                "has_valid_events" if valid else
                "mapped_no_programmes" if ids else "no_source_mapping"
            ),
        })
    return result

def augment(package_dir: Path) -> dict:
    package_dir = package_dir.resolve()
    guide_path = package_dir / "dist" / "guide.json"
    catalog_path = package_dir / "channels.json"
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    today = now.date()
    dates = [today + timedelta(days=i) for i in range(LOOKAHEAD_DAYS)]
    now_ms = int(now.timestamp() * 1000)
    window_start = now_ms - 6 * 60 * 60 * 1000
    window_end = int((now + timedelta(days=LOOKAHEAD_DAYS)).timestamp() * 1000)

    catalog_ok = True
    catalog_error = None
    try:
        remote_catalog = get_channel_catalog()
        available_ids = {item["externalChannelId"] for item in remote_catalog}
        known_available = available_ids.intersection(CHANNEL_MAP)
        channel_names = {
            item["externalChannelId"]: item["name"]
            for item in remote_catalog
            if item["externalChannelId"] in known_available
        }
        unmatched_sports_channels = find_unmapped_sports_channels(remote_catalog)
        print(
            f"Orange TV: catálogo remoto con {len(known_available)} IDs mapeados; "
            f"{len(unmatched_sports_channels)} candidatos deportivos adicionales sin asociación"
        )
    except Exception as exc:
        catalog_ok = False
        catalog_error = f"{type(exc).__name__}: {exc}"
        print(f"Orange TV: catálogo remoto no disponible ({catalog_error}); se probarán IDs verificados")
        known_available = set(CHANNEL_MAP)
        unmatched_sports_channels = []
        channel_names = {
            source_id: str(catalog[index].get("name", ""))
            for source_id, index in CHANNEL_MAP.items()
            if index < len(catalog)
        }
    programmes, successful_segments, failed_segments = collect_programmes(
        known_available,
        dates,
        window_start,
        window_end,
        unmatched_sports_channels=unmatched_sports_channels,
        now_ms=now_ms,
        channel_names=channel_names,
    )
    total_segments = len(dates) * 3

    by_name = {channel.get("name"): channel for channel in guide.get("channels", [])}
    added_programmes = 0
    channels_with_data = 0
    matched_indices = set()
    for index, incoming in programmes.items():
        if not incoming:
            continue
        if index >= len(catalog):
            continue
        name = catalog[index]["name"]
        current = by_name.get(name)
        if current is None:
            current = {"name": name, "source": 4, "updated": now_ms, "shows": []}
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
    health[:] = [item for item in health if item.get("name") != "Orange TV EPG"]
    # The catalogue is an optional discovery layer: verified static IDs still
    # provide a complete EPG fetch when Orange blocks or changes that endpoint.
    # Report the source as operational when every schedule segment succeeded,
    # while exposing catalogue degradation separately for diagnostics.
    overall_ok = successful_segments > 0 and failed_segments == 0
    degraded = not catalog_ok or failed_segments > 0
    health.append({
        "name": "Orange TV EPG",
        "ok": overall_ok,
        "degraded": degraded,
        "window_days": LOOKAHEAD_DAYS,
        "request_ok": successful_segments > 0,
        "catalog_ok": catalog_ok,
        "catalog_error": catalog_error,
        "segments_ok": successful_segments,
        "segments_total": total_segments,
        "segments_failed": failed_segments,
        "catalog_channels": len(known_available),
        "channels_with_programmes": channels_with_data,
        "added_programmes": added_programmes,
        "channel_diagnostics": build_channel_diagnostics(catalog, known_available, programmes, now_ms=now_ms),
        "unmatched_sports_channels": unmatched_sports_channels,
    })
    temp = guide_path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(guide, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temp.replace(guide_path)
    return {
        "ok": overall_ok,
        "degraded": degraded,
        "request_ok": successful_segments > 0,
        "catalog_ok": catalog_ok,
        "catalog_error": catalog_error,
        "segments_ok": successful_segments,
        "segments_total": total_segments,
        "segments_failed": failed_segments,
        "window_days": LOOKAHEAD_DAYS,
        "catalog_channels": len(known_available),
        "channels_with_programmes": channels_with_data,
        "added_programmes": added_programmes,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    try:
        stats = augment(args.package)
        print("Orange TV EPG:", json.dumps(stats, ensure_ascii=False))
        record_source_check(
            args.package,
            "Orange TV EPG",
            stats.get("ok", False),
            (stats.get("catalog_error") if not stats.get("ok") else None) or (
                f"Fallaron {stats.get('segments_failed', 0)} de "
                f"{stats.get('segments_total', 0)} segmentos EPG"
                if stats.get("segments_failed", 0) else None
            ),
        )
    except Exception as exc:
        print(f"Orange TV EPG no disponible; se conserva el resto de la guía: {type(exc).__name__}: {exc}")
        record_source_check(args.package, "Orange TV EPG", False, str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

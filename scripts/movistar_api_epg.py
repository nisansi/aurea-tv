#!/usr/bin/env python3
"""Supplement Áurea's guide from Movistar's public OTT EPG JSON endpoint.

The endpoint and response fields follow the public iptv-org Movistar scraper.
Only exact, unambiguous channel mappings and valid, non-placeholder events are
merged. Existing guide entries retain priority.
"""
from __future__ import annotations

import argparse
import json
import math
import re
try:
    from scripts.epg_health import record_source_check, read_response_limited, urlopen_with_retry
except ModuleNotFoundError:
    from epg_health import record_source_check, read_response_limited, urlopen_with_retry
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

API_BASE = "https://ottcache.dof6.com/movistarplus/webplayer/OTT"
DEMARCATION = "18"
MADRID = ZoneInfo("Europe/Madrid")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Referer": "https://www.movistarplus.es/programacion-tv",
}

# Explicit aliases for the public Movistar channel names that differ from
# Áurea's display names. Values are catalogue indexes in channels.json.
CHANNEL_NAME_MAP = {
    "M+ LALIGA": 13,
    "M+ LALIGA 2": 14,
    "M+ LALIGA 3": 15,
    "M+ LALIGA 4": 16,
    "M+ LALIGA 5": 17,
    "M+ LALIGA 6": 18,
    "LALIGA TV HYPERMOTION": 19,
    "LALIGA TV HYPERMOTION 2": 20,
    "LALIGA TV HYPERMOTION 3": 21,
    "LALIGA TV HYPERMOTION 4": 22,
    "LALIGA TV HYPERMOTION 5": 23,
    "DAZN LALIGA": 24,
    "DAZN LALIGA 2": 25,
    "DAZN LALIGA 3": 26,
    "DAZN LALIGA 4": 27,
    "DAZN LALIGA 5": 28,
    "M+ LIGA DE CAMPEONES": 29,
    **{f"M+ LIGA DE CAMPEONES {i}": 28 + i for i in range(2, 11)},
    "PRIMERA FEDERACIÓN": 39,
    "DAZN 1": 42,
    "DAZN 2": 43,
    "DAZN 3": 44,
    "DAZN 4": 45,
    "DAZN F1": 46,
    "DAZN MOTOGP": 47,
    "DAZN BALONCESTO": 48,
    "M+ BALONCESTO": 49,
    "DAZN BALONCESTO 2": 50,
    "DAZN BALONCESTO 3": 51,
    "M+ BALONCESTO 2": 52,
    "M+ BALONCESTO 3": 53,
    "M+ BALONCESTO 4": 54,
    "M+ BALONCESTO 5": 55,
}

FILLERS = {
    "loop", "disfruta de dazn en movistar plus", "sin programación",
    "sin programacion", "programación no disponible",
    "programacion no disponible",
}


def normalize(value: str) -> str:
    value = re.sub(r"\s+(?:HD|SD)$", "", " ".join((value or "").split()), flags=re.I)
    value = unicodedata.normalize("NFKD", value).casefold()
    return "".join(ch for ch in value if not unicodedata.combining(ch))


def channel_index(name: str) -> int | None:
    key = normalize(name)
    for label, index in CHANNEL_NAME_MAP.items():
        if normalize(label) == key:
            return index
    return None


def parse_epoch_ms(value) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number) or number < 0:
        return None
    # Movistar returns Unix milliseconds. Also tolerate seconds explicitly.
    if number < 100_000_000_000:
        number *= 1000
    if not math.isfinite(number):
        return None
    return int(number)


def parse_event(item: dict, channel_name: str, window_start: int, window_end: int) -> dict | None:
    if not isinstance(item, dict):
        return None
    title = " ".join(str(item.get("Titulo") or item.get("title") or "").split())
    if not title:
        return None
    normalized = normalize(title)
    if normalized == normalize(channel_name) or normalized in FILLERS:
        return None
    if normalized.startswith("disfruta de dazn"):
        return None

    start = parse_epoch_ms(item.get("FechaHoraInicio", item.get("start")))
    end = parse_epoch_ms(item.get("FechaHoraFin", item.get("stop")))
    if start is None or end is None or start >= end:
        return None
    if end - start > 24 * 60 * 60 * 1000:
        return None
    if end <= window_start or start >= window_end:
        return None

    event = {"start": start, "end": end, "title": title}
    description = " ".join(str(item.get("Resena") or item.get("description") or "").split())
    if description:
        event["description"] = description[:850]
    return event


def request_json(url: str):
    request = urllib.request.Request(url, headers=HEADERS)
    with urlopen_with_retry(request, timeout=25) as response:
        return json.loads(read_response_limited(response, 10 * 1024 * 1024).decode("utf-8"))


def _list_payload(payload, keys: tuple[str, ...], *, allow_single: bool = False) -> list:
    """Unwrap list responses without treating a valid empty list as missing."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in keys:
            if key not in payload or payload[key] is None:
                continue
            value = payload[key]
            if isinstance(value, list):
                return value
            raise ValueError(f"La respuesta OTT contiene un campo {key} que no es una lista")
        if allow_single:
            return [payload]
    raise ValueError("La respuesta OTT no contiene una lista válida")


def fetch_channel_catalog() -> list[dict]:
    query = urllib.parse.urlencode({
        "mdrm": "true", "tlsstream": "true",
        "demarcation": DEMARCATION, "version": "8",
    })
    payload = request_json(f"{API_BASE}/contents/channels?{query}")
    return _list_payload(payload, ("data", "channels", "response"))


def fetch_channel_day(channel_id: str, day: datetime):
    query = urllib.parse.urlencode({
        "from": day.strftime("%Y-%m-%dT00:00:00"),
        "span": "1",
        "channel": channel_id,
        "version": "8",
        "mdrm": "true",
        "tlsstream": "true",
        "demarcation": DEMARCATION,
    })
    payload = request_json(f"{API_BASE}/epg?{query}")
    return _list_payload(payload, ("data", "programs", "programmes"), allow_single=True)


def _valid_show(show) -> bool:
    """Return whether a guide row has safe, finite, increasing timestamps."""
    if not isinstance(show, dict) or not isinstance(show.get("title"), str) or not show["title"].strip():
        return False
    start, end = show.get("start"), show.get("end")
    if isinstance(start, bool) or isinstance(end, bool):
        return False
    if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
        return False
    try:
        return math.isfinite(start) and math.isfinite(end) and start < end
    except (OverflowError, TypeError, ValueError):
        # math.isfinite converts integers to float; absurdly large integers
        # can overflow during that conversion and must not break guide merges.
        return False


def merge(existing: list[dict], incoming: list[dict]) -> tuple[list[dict], int]:
    existing_items = existing if isinstance(existing, list) else []
    incoming_items = incoming if isinstance(incoming, list) else []
    result = [dict(item) for item in existing_items if _valid_show(item)]
    added = 0
    valid_incoming = [item for item in incoming_items if _valid_show(item)]
    for event in sorted(valid_incoming, key=lambda x: (x["start"], x["end"], x["title"])):
        if any(x["start"] == event["start"] and normalize(x["title"]) == normalize(event["title"]) for x in result):
            continue
        if any(x["start"] < event["end"] and x["end"] > event["start"] for x in result):
            continue
        result.append(dict(event))
        added += 1
    result.sort(key=lambda x: (x["start"], x["end"]))
    return result, added


def augment(package_dir: Path, channels_payload: list[dict] | None = None,
            fetcher=fetch_channel_day) -> dict:
    package_dir = package_dir.resolve()
    guide_path = package_dir / "dist" / "guide.json"
    catalog_path = package_dir / "channels.json"
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

    # Validate package structures before any API work or file mutation. A
    # malformed catalogue can shift index-based mappings onto the wrong
    # channel, so fail closed instead of silently importing under a bad name.
    if not isinstance(guide, dict):
        raise ValueError("guide.json debe contener un objeto JSON")
    if not isinstance(catalog, list):
        raise ValueError("channels.json debe contener una lista de canales")
    if any(
        not isinstance(item, dict)
        or not isinstance(item.get("name"), str)
        or not item["name"].strip()
        for item in catalog
    ):
        raise ValueError("channels.json contiene una entrada sin nombre de canal válido")
    for field in ("channels", "matched", "health"):
        if field in guide and not isinstance(guide[field], list):
            raise ValueError(f"guide.json contiene un campo {field} que no es una lista")
    if any(not isinstance(item, dict) for item in guide.get("channels", [])):
        raise ValueError("guide.json contiene una entrada de canal que no es un objeto")

    channels = channels_payload if channels_payload is not None else fetch_channel_catalog()
    if not isinstance(channels, list):
        raise ValueError("El catálogo OTT recibido no es una lista")
    selected = {}
    unmatched = []
    sports_tokens = ("laliga", "hypermotion", "campeones", "dazn", "motogp",
                     "federacion", "federación", "baloncesto", "basket", "acb")
    for channel in channels:
        if not isinstance(channel, dict):
            continue
        name = " ".join(str(channel.get("Nombre") or channel.get("name") or "").split())
        channel_id = str(channel.get("CodCadenaTv") or channel.get("site_id") or "").strip()
        index = channel_index(name)
        if not channel_id or not name:
            continue
        if index is None:
            normalized_name = normalize(name)
            if any(normalize(token) in normalized_name for token in sports_tokens):
                unmatched.append({"source_id": channel_id, "display_name": name})
            continue
        if index < len(catalog) and catalog[index].get("name"):
            selected.setdefault(index, (channel_id, name))
    unmatched.sort(key=lambda item: (item["display_name"].casefold(), item["source_id"]))

    now = datetime.now(MADRID)
    now_ms = int(now.timestamp() * 1000)
    start_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    window_start = now_ms - 6 * 60 * 60 * 1000
    window_end = int((now + timedelta(days=3)).timestamp() * 1000)

    # The API repeats the channel name as six generic blocks on inactive feeds.
    # Avoid polling channels whose current guide already has >=10 events in the
    # same window; keep checking sparse/empty channels so matchday schedules
    # can appear without spending requests on already-covered main feeds.
    existing_by_name = {item.get("name"): item for item in guide.get("channels", [])}
    queried = {}
    skipped_covered = {}
    for index, source in selected.items():
        current = existing_by_name.get(catalog[index].get("name"), {})
        current_shows = current.get("shows", [])
        if not isinstance(current_shows, list):
            current_shows = []
        active = [show for show in current_shows
                  if _valid_show(show)
                  and show["start"] < window_end and show["end"] > now_ms]
        if len(active) >= 10:
            skipped_covered[index] = source
        else:
            queried[index] = source

    jobs = [(index, channel_id, name, start_day + timedelta(days=offset))
            for index, (channel_id, name) in queried.items()
            for offset in range(3)]

    programmes: dict[int, list[dict]] = {}
    raw_counts: dict[int, int] = {}
    raw_title_samples: dict[int, list[str]] = {}
    valid_counts: dict[int, int] = {}
    added_counts: dict[int, int] = {}
    errors = {}
    successful = 0
    successful_by_index: dict[int, int] = {}

    def channel_status(index: int, channel_id: str) -> str:
        if index in skipped_covered:
            return "skipped_covered"
        if valid_counts.get(index, 0):
            return "has_valid_events"
        had_errors = any(key.startswith(channel_id + ":") for key in errors)
        if had_errors and successful_by_index.get(index, 0):
            return "partial_source_error"
        if had_errors:
            return "source_error"
        return "mapped_no_programmes"

    def run(job):
        index, channel_id, name, day = job
        return index, channel_id, name, fetcher(channel_id, day)

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(run, job): job for job in jobs}
        for future in as_completed(futures):
            index, channel_id, name, day = futures[future]
            try:
                _, _, _, raw_events = future.result()
                if not isinstance(raw_events, list):
                    raise ValueError(
                        "La respuesta de programación no es una lista "
                        f"(recibido {type(raw_events).__name__})"
                    )
                successful += 1
                successful_by_index[index] = successful_by_index.get(index, 0) + 1
                raw_counts[index] = raw_counts.get(index, 0) + len(raw_events)
                samples = raw_title_samples.setdefault(index, [])
                for raw in raw_events:
                    if not isinstance(raw, dict):
                        continue
                    raw_title = " ".join(str(raw.get("Titulo") or raw.get("title") or "").split())
                    if raw_title and len(samples) < 3 and raw_title not in samples:
                        samples.append(raw_title[:140])
                for raw in raw_events:
                    event = parse_event(raw, name, window_start, window_end)
                    if event:
                        programmes.setdefault(index, []).append(event)
                        if event["end"] > now_ms:
                            valid_counts[index] = valid_counts.get(index, 0) + 1
            except Exception as exc:
                errors[f"{channel_id}:{day.date().isoformat()}"] = f"{type(exc).__name__}: {exc}"

    by_name = {channel.get("name"): channel for channel in guide.get("channels", [])}
    added = 0
    channels_with_data = 0
    matched = set()
    for index, events in programmes.items():
        if index >= len(catalog) or not events:
            continue
        name = catalog[index]["name"]
        current = by_name.get(name)
        if current is None:
            current = {"name": name, "source": 5, "updated": int(now.timestamp() * 1000), "shows": []}
            guide.setdefault("channels", []).append(current)
            by_name[name] = current
        merged, count = merge(current.get("shows", []), events)
        current["shows"] = merged
        added_counts[index] = count
        if count:
            current["updated"] = int(now.timestamp() * 1000)
            added += count
        if any(isinstance(show.get("end"), (int, float)) and show["end"] > now_ms for show in merged):
            channels_with_data += 1
            matched.add(index)

    guide["channels"].sort(key=lambda ch: next(
        (i for i, item in enumerate(catalog) if item["name"] == ch.get("name")), 999
    ))
    guide["matched"] = sorted(set(guide.get("matched", [])) | matched)
    source_diagnostics = []
    for index, channel in enumerate(catalog):
        selected_source = selected.get(index)
        if selected_source is None:
            source_diagnostics.append({
                "channel": channel.get("name", f"channel-{index}"),
                "source_ids": [], "raw_events": 0, "valid_events": 0,
                "status": "no_source_mapping",
            })
            continue
        channel_id, _source_name = selected_source
        source_diagnostics.append({
            "channel": channel.get("name", f"channel-{index}"),
            "source_ids": [channel_id],
            "raw_events": raw_counts.get(index, 0),
            "valid_events": valid_counts.get(index, 0),
            "requests_ok": successful_by_index.get(index, 0),
            "requests_total": 0 if index in skipped_covered else 3,
            "status": channel_status(index, channel_id),
        })
    health = guide.setdefault("health", [])
    health[:] = [item for item in health if item.get("name") != "Movistar OTT API EPG"]
    health.append({
        "name": "Movistar OTT API EPG",
        "ok": successful > 0 or bool(skipped_covered),
        "degraded": bool(errors or unmatched),
        "catalog_ok": True,
        "request_ok": successful > 0 or bool(skipped_covered),
        "request_coverage_percent": round(100 * successful / len(jobs), 1) if jobs else 100.0,
        "requests_ok": successful,
        "requests_total": len(jobs),
        "request_errors_count": len(errors),
        "request_error_samples": [
            f"{key}: {value}" for key, value in list(sorted(errors.items()))[:3]
        ],
        "channels_with_programmes": channels_with_data,
        "channels_skipped_as_already_covered": [
            catalog[index]["name"] for index in sorted(skipped_covered)
        ],
        "added_programmes": added,
        "channel_diagnostics": source_diagnostics,
        "unmatched_sports_channels": unmatched,
    })
    temp = guide_path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(guide, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temp.replace(guide_path)

    return {
        "api_channels_matched": len(selected),
        "requests_ok": successful,
        "requests_total": len(jobs),
        "channels_with_programmes": channels_with_data,
        "added_programmes": added,
        "errors": errors,
        "channel_diagnostics": [
            {
                "channel": catalog[index]["name"],
                "source_id": channel_id,
                "raw_events": raw_counts.get(index, 0),
                "sample_titles": raw_title_samples.get(index, []),
                "valid_events": valid_counts.get(index, 0),
                "added_events": added_counts.get(index, 0),
                "requests_ok": successful_by_index.get(index, 0),
                "requests_total": 0 if index in skipped_covered else 3,
                "status": channel_status(index, channel_id),
            }
            for index, (channel_id, _name) in sorted(selected.items())
        ],
        "api_channels_queried": len(queried),
        "channels_skipped_as_already_covered": [catalog[index]["name"] for index in sorted(skipped_covered)],
        "unmatched_sports_channels": unmatched,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    try:
        stats = augment(args.package)
        print("Movistar OTT API EPG:", json.dumps(stats, ensure_ascii=False))
        record_source_check(args.package, "Movistar OTT API EPG", stats.get("requests_ok", 0) > 0)
    except Exception as exc:
        print(f"Movistar OTT API no disponible; se conserva el resto de la guía: {type(exc).__name__}: {exc}")
        record_source_check(args.package, "Movistar OTT API EPG", False, str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Supplement Áurea's guide from the public Movistar Plus XMLTV build.

The upstream project publishes a daily guide under the Unlicense. We only
import explicitly mapped sports channels and discard channel-identification
placeholders (not actual programme titles). Existing events always win.
"""
from __future__ import annotations

import argparse
import json
import re
try:
    from scripts.epg_health import record_source_check, read_response_limited, urlopen_with_retry
except ModuleNotFoundError:
    from epg_health import record_source_check, read_response_limited, urlopen_with_retry
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from zoneinfo import ZoneInfo
from pathlib import Path
from typing import Any

SOURCE_URL = "https://raw.githubusercontent.com/raulfdeztdo/epg/main/guide.xml"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
MOVISTAR_PAGE = "https://www.movistarplus.es/programacion-tv/{slug}/{day}"
MADRID = ZoneInfo("Europe/Madrid")
LIVE_MAX_AGE_MS = 90 * 60 * 1000
LIVE_OVERTIME_GRACE_MS = 30 * 60 * 1000
LOOKAHEAD_DAYS = 7
HTML_LOOKAHEAD_DAYS = 3

# Exact site_id values from the upstream Movistar Plus channel catalogue,
# mapped to positions in Áurea's 56-channel channels.json.
CHANNEL_MAP = {
    "mliga": 13, "mlig1": 14, "mlig2": 15, "mlig3": 16,
    "mligs": 19, "mligs2": 20, "mligs3": 21,
    "daznli": 24, "daznl2": 25,
    "chapio": 29, "chap1": 30, "chap2": 31, "chap3": 32, "chap4": 33,
    "m1sd": 42, "m2sd": 43, "dazn3": 44, "dazn4": 45, "mvf1": 46,
    # Separate basketball channels; do not merge these into DAZN ACB or M+ Baloncesto.
    "dazb2": 50, "dazb3": 51,
    "mbalc2": 52, "mbalc3": 53, "mbalc4": 54, "mbalc5": 55,
}
# Official Movistar schedule slugs: chap3 is channel 4, chap4 is channel 5,
# and chap13 is channel 14. The sequence is 1-based.
HTML_CHANNEL_MAP = {
    "mcopa": 39,
    "mlig3": 16,   # M+ LALIGA 4; official Movistar schedule slug.
    "mligs3": 21,  # LALIGA TV HYPERMOTION 3; official Movistar schedule slug.
    "dazn3": 44,
    "dazn4": 45,
    **{f"chap{i}": 29 + i for i in range(1, 10)},
}
HTML_CHANNEL_NAMES = {
    "mcopa": "Primera Federación",
    "mlig3": "M+ LALIGA 4",
    "mligs3": "LALIGA TV HYPERMOTION 3",
    "dazn3": "DAZN 3",
    "dazn4": "DAZN 4",
    **{f"chap{i}": f"M+ Liga de Campeones {i + 1}" for i in range(1, 10)},
}
# Channel landing pages expose a second, official schedule view. These exact
# URLs are verified against Movistar's public channel pages. They are queried
# only for today's schedule and only accepted after validating the H1 identity.
LANDING_CHANNEL_MAP = {
    "mliga": (13, "m-plus-laliga-tv", "M+ LALIGA"),
    "mlig1": (14, "m-plus-fanzone", "M+ LALIGA 2"),
    "mlig3": (16, "m-plus-laliga-tv-4", "M+ LALIGA 4"),
    "mligs": (19, "laliga-tv-hypermotion", "LALIGA TV HYPERMOTION"),
    "mligs2": (20, "laliga-tv-hypermotion-2", "LALIGA TV HYPERMOTION 2"),
    "mligs3": (21, "laliga-tv-hypermotion-3", "LALIGA TV HYPERMOTION 3"),
    "daznli": (24, "dazn-laliga", "DAZN LALIGA"),
    "daznl2": (25, "dazn-laliga-2", "DAZN LALIGA 2"),
    "chapio": (29, "m-plus-liga-de-campeones", "M+ Liga de Campeones"),
    "chap1": (30, "m-liga-de-campeones-1", "M+ Liga de Campeones 2"),
    "m1sd": (42, "dazn-1", "DAZN 1"),
}

FILLER_TITLES = {
    "M+ LALIGA 2", "M+ LALIGA 3", "M+ LALIGA 4",
    "LALIGA TV HYPERMOTION", "LALIGA TV HYPERMOTION 2",
    "LALIGA TV HYPERMOTION 3", "DAZN LALIGA", "DAZN LALIGA 2",
    "M+ LIGA DE CAMPEONES 2", "M+ LIGA DE CAMPEONES 3",
    "M+ LIGA DE CAMPEONES 4", "M+ LIGA DE CAMPEONES 5",
    "DISFRUTA DE DAZN EN MOVISTAR PLUS",
}

def is_placeholder_title(title: str, channel_name: str) -> bool:
    normalized = normalize(title)
    if not normalized:
        return True
    if normalized == normalize(channel_name) or normalized == "loop":
        return True
    if normalized.upper() in FILLER_TITLES:
        return True
    if normalized.startswith("disfruta de dazn en movistar plus"):
        return True
    if normalized.startswith("proximo partido -"):
        return True
    return False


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
    value = re.sub(r"\s+(?:HD|SD)$", "", " ".join((value or "").split()), flags=re.I)
    value = unicodedata.normalize("NFKD", value).casefold()
    return "".join(char for char in value if not unicodedata.combining(char))


def catalog_name_map(catalog: list[dict]) -> dict[str, int]:
    """Build only unambiguous exact-name/alias matches from Áurea's catalogue."""
    candidates: dict[str, set[int]] = {}
    for index, channel in enumerate(catalog):
        for name in [channel.get("name", ""), *channel.get("aliases", [])]:
            key = normalize(name)
            if key:
                candidates.setdefault(key, set()).add(index)
    return {key: next(iter(indices)) for key, indices in candidates.items() if len(indices) == 1}


def parse_programme(node: ET.Element, channel_name: str, window_start: int, window_end: int) -> dict | None:
    title_node = node.find("title")
    title = " ".join((title_node.text or "").split()) if title_node is not None else ""
    if not title:
        return None
    if is_placeholder_title(title, channel_name):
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



class MovistarPageParser(HTMLParser):
    """Extract Movistar's div#ele-* programme cards."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.records = []
        self.current = None
        self.depth = 0
        self.capture = None
        self.capture_parts = []
        self.page_capture = None
        self.page_parts = []
        self.page_heading = ""
        self.page_title = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div" and (attrs.get("id") or "").startswith("ele-"):
            if self.current is not None:
                self._finish_record()
            self.current = {"title": "", "time": ""}
            self.depth = 1
            return
        if tag in {"h1", "title"}:
            self.page_capture = tag
            self.page_parts = []
        if self.current is None:
            return
        if tag == "div":
            self.depth += 1
        if tag == "li":
            classes = set((attrs.get("class") or "").split())
            self.capture = "title" if "title" in classes else ("time" if "time" in classes else None)
            self.capture_parts = []

    def handle_data(self, data):
        if self.capture:
            self.capture_parts.append(data)
        if self.page_capture:
            self.page_parts.append(data)

    def handle_endtag(self, tag):
        if self.page_capture == tag:
            value = " ".join("".join(self.page_parts).split())
            if tag == "h1":
                self.page_heading = value
            elif tag == "title":
                self.page_title = value
            self.page_capture = None
            self.page_parts = []
        if self.current is None:
            return
        if tag == "li" and self.capture:
            self.current[self.capture] = " ".join("".join(self.capture_parts).split())
            self.capture = None
            self.capture_parts = []
        if tag == "div":
            self.depth -= 1
            if self.depth <= 0:
                self._finish_record()

    def close(self):
        super().close()
        if self.current is not None:
            self._finish_record()

    def _finish_record(self):
        if self.current:
            title = self.current.get("title", "").strip()
            time_text = self.current.get("time", "").strip()
            if title and time_text:
                self.records.append({"title": title, "time": time_text})
        self.current = None
        self.depth = 0
        self.capture = None
        self.capture_parts = []


def parse_movistar_page(payload: str, day: date, channel_name: str,
                        window_start: int, window_end: int) -> list[dict]:
    parser = MovistarPageParser()
    parser.feed(payload)
    parser.close()
    page_identity = normalize(parser.page_heading + " " + parser.page_title)
    if normalize(channel_name) not in page_identity:
        raise ValueError("La página descargada no corresponde al canal " + channel_name)
    starts = []
    previous_hour = -1
    day_offset = 0
    for item in parser.records:
        if is_placeholder_title(item["title"], channel_name):
            continue
        try:
            hour, minute = (int(part) for part in item["time"].split(":"))
            if hour > 23 or minute > 59:
                continue
        except (ValueError, TypeError):
            continue
        if previous_hour >= 0 and hour < previous_hour and previous_hour >= 12:
            day_offset += 1
        previous_hour = hour
        start = datetime(day.year, day.month, day.day, hour, minute, tzinfo=MADRID)
        start += timedelta(days=day_offset)
        starts.append((item["title"], int(start.timestamp() * 1000)))
    programmes = []
    for index, (title, start) in enumerate(starts):
        end = starts[index + 1][1] if index + 1 < len(starts) else start + 2 * 60 * 60 * 1000
        if end <= start:
            end = start + 2 * 60 * 60 * 1000
        if end > window_start and start < window_end:
            programmes.append({"start": start, "end": end, "title": title})
    return programmes


class ChannelLandingScheduleParser(HTMLParser):
    """Read the 'Hoy en <channel>' section from Movistar channel landing pages."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.heading_tag = None
        self.heading_parts = []
        self.in_schedule = False
        self.schedule_parts = []
        self.found_schedule = False
        self.schedule_date = None

    def handle_starttag(self, tag, attrs):
        if tag in {"h2", "h3"}:
            self.heading_tag = tag
            self.heading_parts = []

    def handle_data(self, data):
        if self.heading_tag:
            self.heading_parts.append(data)
        elif self.in_schedule:
            self.schedule_parts.append(data)

    def handle_endtag(self, tag):
        if self.heading_tag == tag:
            heading = " ".join("".join(self.heading_parts).split())
            if normalize(heading).startswith("hoy en "):
                self.in_schedule = True
                self.found_schedule = True
            else:
                date_match = re.search(
                    r"\b(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b",
                    normalize(heading),
                )
                if date_match:
                    months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
                              "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
                    self.schedule_date = (int(date_match.group(1)), months[date_match.group(2)])
                    self.in_schedule = True
                    self.found_schedule = True
                elif self.in_schedule:
                    self.in_schedule = False
            self.heading_tag = None
            self.heading_parts = []


def parse_channel_landing_page_data(
    payload: str, day: date, channel_name: str,
    window_start: int, window_end: int, observed_at_ms: int | None = None,
) -> tuple[list[dict], dict | None]:
    """Parse timed listings plus the explicitly labelled live slot, without inventing its start."""
    identity_parser = MovistarPageParser()
    identity_parser.feed(payload)
    identity_parser.close()
    identity = normalize(identity_parser.page_heading + " " + identity_parser.page_title)
    if normalize(channel_name) not in identity:
        raise ValueError("La ficha descargada no corresponde al canal " + channel_name)

    parser = ChannelLandingScheduleParser()
    parser.feed(payload)
    parser.close()
    if not parser.found_schedule:
        raise ValueError("La ficha oficial no contiene la sección de programación de hoy")
    if parser.schedule_date and parser.schedule_date != (day.day, day.month):
        raise ValueError("La ficha oficial muestra una fecha distinta a la consultada")

    content = " ".join(" ".join(parser.schedule_parts).split())
    live_title = None
    live_marker = re.search(r"\bAhora\s+en\s+emisión\b", content, flags=re.I)
    if live_marker:
        live_text = content[live_marker.end():]
        # The landing-page text stream may continue with the next scheduled
        # time cards. Never absorb those cards into the live programme title.
        live_text = re.split(
            r"(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d(?!\d)",
            live_text, maxsplit=1,
        )[0]
        live_text = re.split(
            r"Ver programación completa|Consulta la programación de todos los canales|"
            r"Ver Guía TV completa|Guía TV completa|background-image|incluido en el pack|"
            r"suscribirme ahora|plan libre|plan gratuito",
            live_text, flags=re.I,
        )[0]
        live_text = re.sub(r"\s+", " ", live_text).strip(" \t\n:;|")
        normalized_live = normalize(live_text)
        normalized_channel = normalize(channel_name)
        if (
            live_text
            and len(live_text) <= 240
            and not is_placeholder_title(live_text, channel_name)
            and not (normalized_live.startswith("deportes ") and normalize(live_text[9:]) == normalized_channel)
            and not any(marker in normalized_live for marker in (
                "ver programacion", "consulta la programacion", "guia tv completa",
                "backgroundimage", "incluido en el pack", "suscribirme ahora",
            ))
        ):
            live_title = live_text

    time_matches = list(re.finditer(r"(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d(?!\d)", content))
    programmes = []
    previous_hour = -1
    day_offset = 0
    for index, match in enumerate(time_matches):
        hour, minute = (int(part) for part in match.group(0).split(":"))
        if previous_hour >= 0 and hour < previous_hour and previous_hour >= 12:
            day_offset += 1
        previous_hour = hour
        title = content[match.end():time_matches[index + 1].start() if index + 1 < len(time_matches) else len(content)].strip(" \t\n:;|")
        # A live slot has no exact start time. Preserve its title separately,
        # rather than folding it into the previous timed programme.
        title = title.split("Ahora en emisión", 1)[0].strip()
        title = re.split(r"Ver programación completa|Consulta la programación de todos los canales", title, flags=re.I)[0].strip()
        title = re.sub(r"\s+", " ", title)
        normalized_title = normalize(title)
        normalized_channel = normalize(channel_name)
        if is_placeholder_title(title, channel_name):
            continue
        if normalized_title.startswith("deportes ") and normalize(title[9:]) == normalized_channel:
            continue
        if any(marker in normalized_title for marker in (
            "ver programacion completa", "consulta la programacion",
            "guia tv completa", "background-image", "incluido en el pack",
            "suscribirme ahora", "plan libre", "plan gratuito",
        )):
            continue
        if normalized_title.startswith("ver programacion"):
            continue
        start_dt = datetime(day.year, day.month, day.day, hour, minute, tzinfo=MADRID) + timedelta(days=day_offset)
        start = int(start_dt.timestamp() * 1000)
        if index + 1 < len(time_matches):
            next_match = time_matches[index + 1]
            next_hour, next_minute = (int(part) for part in next_match.group(0).split(":"))
            next_offset = day_offset + (1 if next_hour < hour and hour >= 12 else 0)
            end_dt = datetime(day.year, day.month, day.day, next_hour, next_minute, tzinfo=MADRID) + timedelta(days=next_offset)
            end = int(end_dt.timestamp() * 1000)
        else:
            end = start + 2 * 60 * 60 * 1000
        if end > start and end > window_start and start < window_end:
            programmes.append({"start": start, "end": end, "title": title})

    live = None
    if live_title:
        observed = observed_at_ms or int(datetime.now(timezone.utc).timestamp() * 1000)
        next_starts = [item["start"] for item in programmes if item["start"] > observed]
        max_valid_until = observed + LIVE_MAX_AGE_MS
        if next_starts:
            valid_until = min(
                min(next_starts) + LIVE_OVERTIME_GRACE_MS,
                max_valid_until,
            )
        else:
            valid_until = max_valid_until
        if valid_until > observed:
            live = {
                "title": live_title,
                "observed_at": observed,
                "valid_until": valid_until,
            }
    return programmes, live


def parse_channel_landing_page(payload: str, day: date, channel_name: str,
                               window_start: int, window_end: int) -> list[dict]:
    """Backward-compatible timed-programme parser."""
    programmes, _ = parse_channel_landing_page_data(
        payload, day, channel_name, window_start, window_end
    )
    return programmes


def fetch_channel_landing_page(slug: str, channel_id: str) -> str:
    url = f"https://www.movistarplus.es/canal/{slug}?id={channel_id}"
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Referer": "https://www.movistarplus.es/canales/"},
    )
    with urlopen_with_retry(request, timeout=20) as response:
        return read_response_limited(response, 8 * 1024 * 1024).decode("utf-8", errors="replace")


def collect_channel_landing_pages(
    window_start: int, window_end: int, observed_at_ms: int | None = None,
) -> tuple[dict[int, list[dict]], dict[int, dict], dict[str, str]]:
    """Read timed schedules and explicitly labelled live slots from verified Movistar pages."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    programmes: dict[int, list[dict]] = {}
    live_now: dict[int, dict] = {}
    errors: dict[str, str] = {}
    today = datetime.now(MADRID).date()
    observed = observed_at_ms or int(datetime.now(timezone.utc).timestamp() * 1000)

    def fetch_one(item):
        channel_id, (index, slug, expected_name) = item
        payload = fetch_channel_landing_page(slug, channel_id)
        parser = MovistarPageParser()
        parser.feed(payload)
        parser.close()
        identity = normalize(parser.page_heading + " " + parser.page_title)
        if normalize(expected_name) not in identity:
            raise ValueError(f"Página oficial no identificada como {expected_name}")
        events, live = parse_channel_landing_page_data(
            payload, today, expected_name, window_start, window_end, observed
        )
        return channel_id, index, events, live

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(fetch_one, item): item for item in LANDING_CHANNEL_MAP.items()}
        for future in as_completed(futures):
            channel_id = futures[future][0]
            try:
                channel_id, index, events, live = future.result()
                if events:
                    programmes.setdefault(index, []).extend(events)
                if live:
                    live_now[index] = live
            except Exception as exc:
                errors[channel_id] = f"{type(exc).__name__}: {exc}"

    for events in programmes.values():
        events.sort(key=lambda item: (item["start"], item["end"], item["title"]))
    return programmes, live_now, errors


def fetch_movistar_page(slug: str, day: date) -> str:
    url = MOVISTAR_PAGE.format(slug=slug, day=day.isoformat())
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Referer": "https://www.movistarplus.es/programacion-tv/"},
    )
    with urlopen_with_retry(request, timeout=20) as response:
        return read_response_limited(response, 8 * 1024 * 1024).decode("utf-8", errors="replace")


def collect_html_channels(window_start: int, window_end: int) -> tuple[dict[int, list[dict]], dict[str, str]]:
    """Fetch official channel pages concurrently; reject mismatched page identities."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    programmes: dict[int, list[dict]] = {}
    errors: dict[str, str] = {}
    today = datetime.now(MADRID).date()
    jobs = [
        (slug, index, today + timedelta(days=offset))
        for slug, index in HTML_CHANNEL_MAP.items()
        for offset in range(HTML_LOOKAHEAD_DAYS)
    ]

    def fetch_one(job):
        slug, index, day = job
        payload = fetch_movistar_page(slug, day)
        items = parse_movistar_page(
            payload, day, HTML_CHANNEL_NAMES[slug], window_start, window_end
        )
        return slug, index, day, items

    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(fetch_one, job): job for job in jobs}
        for future in as_completed(futures):
            slug, index, day = futures[future]
            try:
                _, index, _, items = future.result()
                if items:
                    programmes.setdefault(index, []).extend(items)
            except Exception as exc:
                errors[f"{slug}:{day.isoformat()}"] = f"{type(exc).__name__}: {exc}"

    for items in programmes.values():
        items.sort(key=lambda item: (item["start"], item["end"], item["title"]))
    return programmes, errors


def merge_programmes(existing: list[dict], incoming: list[dict]) -> tuple[list[dict], int]:
    """Merge validated schedules; keep existing events authoritative on overlap."""
    import math

    def valid_interval(programme: object) -> bool:
        if not isinstance(programme, dict):
            return False
        title = programme.get("title")
        start, end = programme.get("start"), programme.get("end")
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

    merged = [dict(p) for p in existing if valid_interval(p)]
    added = 0
    candidates = [p for p in incoming if valid_interval(p)]
    for candidate in sorted(candidates, key=lambda p: (p["start"], p["end"], p["title"])):
        if any(p["start"] == candidate["start"] and normalize(p["title"]) == normalize(candidate["title"]) for p in merged):
            continue
        if any(p["start"] < candidate["end"] and p["end"] > candidate["start"] for p in merged):
            continue
        merged.append(dict(candidate))
        added += 1
    merged.sort(key=lambda p: (p["start"], p["end"]))
    return merged, added


def build_channel_diagnostics(catalog: list[dict], source_channels: dict[str, str],
                             resolved_channels: dict[str, int], root: ET.Element,
                             window_start: int, window_end: int,
                             html_programmes: dict[int, list[dict]],
                             now_ms: int | None = None,
                             html_errors: dict[str, str] | None = None) -> list[dict]:
    """Explain current listings and per-channel errors across Movistar pages."""
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000) if now_ms is None else now_ms
    html_errors = html_errors or {}
    by_index: dict[int, list[dict]] = {}
    for channel_id, index in resolved_channels.items():
        if not 0 <= index < len(catalog) or channel_id not in source_channels:
            continue
        channel_name = source_channels[channel_id]
        nodes = root.findall(f'programme[@channel="{channel_id}"]')
        valid = 0
        placeholders = 0
        for node in nodes:
            title_node = node.find("title")
            raw_title = " ".join((title_node.text or "").split()) if title_node is not None else ""
            if is_placeholder_title(raw_title, channel_name):
                placeholders += 1
            event = parse_programme(node, channel_name, window_start, window_end)
            if event is not None and event["end"] > now_ms:
                valid += 1
        by_index.setdefault(index, []).append({
            "id": channel_id,
            "display_name": channel_name,
            "xmltv_entries": len(nodes),
            "placeholder_entries": placeholders,
            "valid_in_window": valid,
        })

    diagnostics = []
    # Áurea's sports/pay-TV section starts at index 13; report every catalogue
    # entry there, including channels absent from the source entirely.
    for index in range(13, len(catalog)):
        channel = catalog[index]
        sources = by_index.get(index, [])
        xmltv_valid = sum(item["valid_in_window"] for item in sources)
        html_count = sum(
            1 for item in html_programmes.get(index, [])
            if isinstance(item.get("end"), (int, float)) and item["end"] > now_ms
        )
        html_source_ids = sorted(slug for slug, target in HTML_CHANNEL_MAP.items() if target == index)
        landing_source_ids = sorted(
            channel_id for channel_id, (target, _slug, _name) in LANDING_CHANNEL_MAP.items()
            if target == index
        )
        failed_html = [
            key for key in html_errors
            if any(key.startswith(slug + ":") for slug in html_source_ids)
        ]
        failed_landing = [
            "landing:" + channel_id for channel_id in landing_source_ids
            if "landing:" + channel_id in html_errors
        ]
        source_errors = len(failed_html) + len(failed_landing)
        has_mapping = bool(sources or html_source_ids or landing_source_ids)
        has_data = bool(xmltv_valid + html_count)
        diagnostics.append({
            "channel": channel.get("name", f"index-{index}"),
            "source_ids": [item["id"] for item in sources],
            "html_source_ids": html_source_ids,
            "landing_source_ids": landing_source_ids,
            "xmltv_entries": sum(item["xmltv_entries"] for item in sources),
            "xmltv_placeholder_entries": sum(item["placeholder_entries"] for item in sources),
            "xmltv_valid_in_window": xmltv_valid,
            "html_valid_in_window": html_count,
            "source_errors": source_errors,
            "status": (
                "partial_source_error" if has_data and source_errors else
                "has_data" if has_data else
                "source_error" if source_errors else
                "mapped_but_empty" if has_mapping else "no_source_mapping"
            ),
        })
    return diagnostics


def download_xml() -> bytes:
    request = urllib.request.Request(
        SOURCE_URL, headers={"User-Agent": USER_AGENT, "Accept": "application/xml,text/xml,*/*"},
    )
    with urlopen_with_retry(request, timeout=45) as response:
        payload = read_response_limited(response, 30 * 1024 * 1024)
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
    window_end = int((now + timedelta(days=LOOKAHEAD_DAYS)).timestamp() * 1000)

    source_channels = {
        node.get("id"): " ".join((node.findtext("display-name") or "").split())
        for node in root.findall("channel")
    }
    # Keep verified provider IDs authoritative, then safely discover additional
    # temporary sports feeds by exact, unique catalogue display-name/alias.
    name_map = catalog_name_map(catalog)
    resolved_channels = dict(CHANNEL_MAP)
    for channel_id, display_name in source_channels.items():
        if channel_id not in resolved_channels:
            index = name_map.get(normalize(display_name))
            if index is not None:
                resolved_channels[channel_id] = index

    programmes: dict[int, list[dict]] = {}
    mapped_found = 0
    for channel_id, index in resolved_channels.items():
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
            programmes.setdefault(index, []).extend(items)

    html_programmes, html_errors = collect_html_channels(window_start, window_end)
    landing_programmes, live_now, landing_errors = collect_channel_landing_pages(window_start, window_end, now_ms)
    guide["live_now"] = {str(index): item for index, item in live_now.items()}
    html_errors.update({f"landing:{key}": value for key, value in landing_errors.items()})
    for index, items in landing_programmes.items():
        html_programmes.setdefault(index, []).extend(items)
    channel_diagnostics = build_channel_diagnostics(
        catalog, source_channels, resolved_channels, root,
        window_start, window_end, html_programmes, now_ms=now_ms,
        html_errors=html_errors,
    )
    for index, items in html_programmes.items():
        programmes.setdefault(index, []).extend(items)

    by_name = {channel.get("name"): channel for channel in guide.get("channels", [])}
    added_programmes = 0
    removed_fillers = 0
    channels_with_data = 0
    matched_indices = set()
    for current in guide.get("channels", []):
        channel_name = current.get("name", "")
        old_shows = current.get("shows", [])
        current["shows"] = [
            show for show in old_shows
            if not is_placeholder_title(show.get("title", ""), channel_name)
        ]
        removed_fillers += len(old_shows) - len(current["shows"])

    for index, incoming in programmes.items():
        if index >= len(catalog):
            continue
        name = catalog[index]["name"]
        current = by_name.get(name)
        if current is None:
            current = {"name": name, "source": 5, "updated": now_ms, "shows": []}
            guide.setdefault("channels", []).append(current)
            by_name[name] = current
        existing_shows = current.get("shows", [])
        merged, added = merge_programmes(existing_shows, incoming)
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
        "degraded": bool(html_errors),
        "request_ok": True,
        "html_error_samples": [
            f"{key}: {value}" for key, value in sorted(html_errors.items())[:5]
        ],
        "window_days": LOOKAHEAD_DAYS,
        "html_window_days": HTML_LOOKAHEAD_DAYS,
        "catalog_channels": mapped_found,
        "channels_with_programmes": channels_with_data,
        "added_programmes": added_programmes,
        "html_channels": len(HTML_CHANNEL_MAP) + len(LANDING_CHANNEL_MAP),
        "html_errors": len(html_errors),
        "currently_airing_channels": len(live_now),
        # Keep the per-channel explanation in guide.json so the app can
        # distinguish an unmapped channel from a mapped feed with placeholders.
        "channel_diagnostics": channel_diagnostics,
    })
    temp = guide_path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(guide, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temp.replace(guide_path)
    return {
        "catalog_channels": mapped_found,
        "channels_with_programmes": channels_with_data,
        "added_programmes": added_programmes,
        "removed_fillers": removed_fillers,
        "html_errors": html_errors,
        "degraded": bool(html_errors),
        "currently_airing_channels": len(live_now),
        "html_channels_with_programmes": sum(1 for index in set(HTML_CHANNEL_MAP.values()) | {value[0] for value in LANDING_CHANNEL_MAP.values()} if index in programmes and programmes[index]),
        "window_days": LOOKAHEAD_DAYS,
        "html_window_days": HTML_LOOKAHEAD_DAYS,
        "channel_diagnostics": channel_diagnostics,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    try:
        stats = augment(args.package)
        print("Movistar Plus EPG:", json.dumps(stats, ensure_ascii=False))
        record_source_check(args.package, "Movistar Plus EPG", True)
    except Exception as exc:
        print(f"Movistar Plus EPG no disponible; se conserva el resto de la guía: {type(exc).__name__}: {exc}")
        record_source_check(args.package, "Movistar Plus EPG", False, str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Refresh the Spanish TV listings for Serie A, Ligue 1 and Bundesliga.

This is a secondary schedule source only. Exact channel numbers still come
from Áurea's EPG; this feed can add DAZN app availability and independently
listed linear services when the EPG lacks a programme row.
"""
from __future__ import annotations

import argparse
import json
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, time as datetime_time, timezone
from zoneinfo import ZoneInfo
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

LEAGUES = {
    135: ("Serie A", "https://www.futbolenlatv.es/competicion/calcio-serie-a"),
    61: ("Ligue 1", "https://www.futbolenlatv.es/competicion/ligue-1"),
    78: ("Bundesliga", "https://www.futbolenlatv.es/competicion/bundesliga"),
}
MAX_AGE_SECONDS = 6 * 60 * 60
USER_AGENT = (
    "Mozilla/5.0 (compatible; AureaTV/1.0; "
    "+https://github.com/nisansi/aurea-tv)"
)
CHANNEL_RE = re.compile(
    r"(?:\bDAZN(?:\s*[1-4])?\b|\bMovistar\s*Plus\+(?=\s|$|\()|"
    r"\bM\+\s*#?\s*Vamos(?:\s*Bar(?:\s*\d+)?)?(?=\s|$|\()|"
    r"\bOrange\s*F[uú]tbol\s*\d+\b|\bTV5MONDE\b)",
    re.IGNORECASE,
)
TIME_RE = re.compile(r"(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d(?!\d)")
STOPWORDS = {
    "fc", "cf", "ac", "as", "ssc", "ss", "cfc", "afc", "sc", "ogc",
    "losc", "rc", "calcio", "club", "stade", "de", "del", "the", "and",
    "fsv", "sv",
}
ALIASES = {
    "internazionale milano": "inter",
    "internazionale": "inter",
    "inter milan": "inter",
    "ac milan": "milan",
    "paris saint germain": "psg",
    "paris sg": "psg",
    "as monaco": "monaco",
    "ogc nice": "nice",
    "stade brestois 29": "brest",
    "stade brestois": "brest",
    "o marseille": "marseille",
    "olympique marseille": "marseille",
    "olympique de marseille": "marseille",
    "o lyonnais": "lyon",
    "olympique lyonnais": "lyon",
    "racing club de lens": "lens",
    "racing club lens": "lens",
    "racing club strasbourg alsace": "strasbourg",
    "strasbourg alsace": "strasbourg",
    "estac troyes": "troyes",
    "bayern munich": "bayern",
    "bayern munchen": "bayern",
    "fc bayern": "bayern",
    "borussia monchengladbach": "gladbach",
    "borussia m gladbach": "gladbach",
    "monchengladbach": "gladbach",
    "fsv mainz 05": "mainz",
    "mainz 05": "mainz",
    "bayer 04 leverkusen": "leverkusen",
    "bayer leverkusen": "leverkusen",
    "rb leipzig": "leipzig",
    "eintracht frankfurt": "frankfurt",
    "fc koln": "koln",
    "1 fc koln": "koln",
    "fc cologne": "koln",
    "1 fc cologne": "koln",
    "cologne": "koln",
    "colonia": "koln",
    "sc freiburg": "freiburg",
    "vfb stuttgart": "stuttgart",
    "tsg hoffenheim": "hoffenheim",
    "werder bremen": "bremen",
    "hamburger sv": "hamburg",
    "fc augsburg": "augsburg",
}


class Node:
    def __init__(self, tag: str, attrs: dict[str, str] | None = None, parent: "Node | None" = None):
        self.tag = tag
        self.attrs = attrs or {}
        self.parent = parent
        self.children: list[Node | str] = []

    def walk(self):
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.walk()

    def text(self) -> str:
        parts: list[str] = []
        for child in self.children:
            if isinstance(child, Node):
                if child.tag == "img" and child.attrs.get("alt"):
                    parts.append(child.attrs["alt"])
                parts.append(child.text())
            else:
                parts.append(child)
        return re.sub(r"\s+", " ", " ".join(parts)).strip()

    def anchors(self):
        for node in self.walk():
            if node.tag == "a":
                label = node.text() or node.attrs.get("title", "")
                if label:
                    yield label


class ScheduleParser(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag.lower(), dict(attrs), self.stack[-1])
        self.stack[-1].children.append(node)
        if tag.lower() not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag.lower() not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        target = tag.lower()
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == target:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if data and self.stack:
            self.stack[-1].children.append(data)


def normalize_text(value: str) -> str:
    value = "".join(
        char for char in unicodedata.normalize("NFD", str(value or ""))
        if not unicodedata.combining(char)
    ).lower()
    value = re.sub(r"&", " and ", value)
    value = re.sub(r"[^a-z0-9]+", " ", value).strip()
    value = re.sub(r"\s+", " ", value)
    return value


def normalize_team(value: str) -> str:
    name = normalize_text(value)
    for source, target in sorted(ALIASES.items(), key=lambda item: -len(item[0])):
        pattern = r"(^| )" + re.escape(source) + r"(?= |$)"
        name = re.sub(pattern, lambda match: match.group(1) + target, name)
    tokens = [token for token in name.split() if token not in STOPWORDS and not re.fullmatch(r"(?:19|20)\d{2}", token)]
    result = " ".join(dict.fromkeys(tokens))
    return ALIASES.get(result, result)


def team_is_present(text: str, team: str) -> bool:
    haystack = set(normalize_team(text).split())
    tokens = [token for token in normalize_team(team).split() if len(token) > 1]
    return bool(tokens) and all(token in haystack for token in tokens)


def extract_labels(text: str, anchors: list[str]) -> tuple[list[str], list[str]]:
    search_text = " | ".join([text, *anchors])
    channels: list[str] = []
    services: list[str] = []

    def add_unique(target: list[str], label: str):
        if label not in target:
            target.append(label)

    for label in anchors:
        normalized = normalize_text(label)
        if re.search(r"\bdazn\s*[1-4]\b", normalized):
            match = re.search(r"\bdazn\s*[1-4]\b", normalized)
            if match:
                add_unique(channels, re.sub(r"\s+", " ", match.group(0)).upper().replace("DAZN", "DAZN "))
        if "movistar plus" in normalized:
            add_unique(channels, "Movistar Plus+")
        if "m vamos bar" in normalized or "vamos bar" in normalized:
            add_unique(channels, "M+ #Vamos Bar")
        elif "m vamos" in normalized or normalized.startswith("vamos"):
            add_unique(channels, "M+ Vamos")
        orange = re.search(r"orange\s*futbol\s*(\d+)?", normalized)
        if orange:
            add_unique(channels, "Orange Fútbol" + ((" " + orange.group(1)) if orange.group(1) else ""))
        if "tv5monde" in normalized:
            add_unique(channels, "TV5MONDE")

    if re.search(r"\bdazn\b", normalize_text(search_text)):
        add_unique(services, "DAZN")
    # Keep linear DAZN channels if explicitly listed by the TV guide.
    for match in re.finditer(r"\bDAZN\s*([1-4])\b", search_text, re.IGNORECASE):
        add_unique(channels, "DAZN " + match.group(1))
    return channels, services


def fetch_page(url: str, timeout: int = 20, retries: int = 3) -> str:
    last_error: Exception | None = None
    for attempt in range(retries):
        request = Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "es-ES,es;q=0.9,en;q=0.7",
                "Cache-Control": "no-cache",
            },
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}")
                raw = response.read(8 * 1024 * 1024)
            return raw.decode("utf-8", errors="replace")
        except Exception as error:
            last_error = error
            if attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
    if last_error:
        raise last_error
    raise RuntimeError("No se pudo descargar la agenda")


def _is_fixture_node(node: Node) -> bool:
    classes = set((node.attrs.get("class") or "").lower().split())
    return "event" in classes


def _fixture_candidates(
    parser: ScheduleParser,
    home: str,
    away: str,
) -> list[tuple[int, int, Node, str]]:
    candidates: list[tuple[int, int, Node, str]] = []
    for order, node in enumerate(parser.root.walk()):
        text = node.text()
        if not text or len(text) > 1800:
            continue
        if not TIME_RE.search(text) or not CHANNEL_RE.search(text):
            continue
        if not team_is_present(text, home) or not team_is_present(text, away):
            continue
        candidates.append((len(text), order, node, text))
    fixture_nodes = [item for item in candidates if _is_fixture_node(item[2])]
    return fixture_nodes or candidates


def find_broadcast(html: str, home: str, away: str) -> dict[str, list[str]] | None:
    parser = ScheduleParser()
    parser.feed(html)
    candidates = _fixture_candidates(parser, home, away)
    if not candidates:
        return None

    channels: list[str] = []
    services: list[str] = []
    for _, _, node, text in candidates:
        row_channels, row_services = extract_labels(text, list(node.anchors()))
        for value in row_channels:
            if value not in channels:
                channels.append(value)
        for value in row_services:
            if value not in services:
                services.append(value)
    if not channels and not services:
        return None
    return {"channels": channels, "services": services}



DATE_RE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
MADRID = ZoneInfo("Europe/Madrid")


def date_context(node: Node) -> datetime.date | None:
    """Find the nearest preceding day heading in the event's DOM group."""
    current = node
    while current.parent is not None:
        parent = current.parent
        try:
            index = parent.children.index(current)
        except ValueError:
            index = len(parent.children)
        for sibling in reversed(parent.children[:index]):
            text = sibling.text() if isinstance(sibling, Node) else str(sibling)
            match = DATE_RE.search(text)
            if match:
                day, month, year = (int(value) for value in match.groups())
                try:
                    return datetime(year, month, day).date()
                except ValueError:
                    return None
        current = parent
    return None


def extract_schedule(html: str, league: str) -> list[dict[str, Any]]:
    """Extract date-stamped fixture rows, merging duplicate representations."""
    parser = ScheduleParser()
    parser.feed(html)
    candidates: list[tuple[int, int, Node, str, list[str]]] = []
    for order, node in enumerate(parser.root.walk()):
        text = node.text()
        if not text or len(text) > 1600 or not TIME_RE.search(text) or not CHANNEL_RE.search(text):
            continue
        anchors = list(node.anchors())
        teams: list[str] = []
        seen: set[str] = set()
        for label in anchors:
            normalized = normalize_text(label)
            if not normalized or CHANNEL_RE.search(label):
                continue
            if re.search(r"\b(?:serie a|bundesliga|ligue 1|francia|italiana|calcio)\b", normalized):
                continue
            team = " ".join(normalize_team(label).split())
            if not team or team in seen:
                continue
            seen.add(team)
            teams.append(label.strip())
        if len(teams) != 2:
            continue
        candidates.append((len(text), order, node, text, teams))

    # Prefer the source's explicit event rows. Ancestor nodes (body/html/root)
    # can include navigation and league rankings, and must never donate channels.
    event_candidates = [item for item in candidates if _is_fixture_node(item[2])]
    selected_candidates = event_candidates or candidates
    selected: dict[str, dict[str, Any]] = {}

    for _, _, node, text, teams in sorted(selected_candidates, key=lambda item: (item[0], item[1])):
        event_date = date_context(node)
        time_match = TIME_RE.search(text)
        if not event_date or not time_match:
            continue
        hour, minute = (int(part) for part in time_match.group(0).split(":"))
        kickoff = datetime.combine(
            event_date, datetime_time(hour=hour, minute=minute), tzinfo=MADRID
        )
        channels, services = extract_labels(text, list(node.anchors()))
        if not channels and not services:
            continue
        home, away = teams[0], teams[1]
        team_key = "|".join(sorted((normalize_team(home), normalize_team(away))))
        key = f"{event_date.isoformat()}|{team_key}"
        timestamp = int(kickoff.timestamp())
        if key in selected:
            current = selected[key]
            # Multiple explicit event cards can advertise different ways to watch
            # the same match; merge only when their kick-off times agree closely.
            if abs(int(current["timestamp"]) - timestamp) > 30 * 60:
                continue
            for channel_name in channels:
                if channel_name not in current["channels"]:
                    current["channels"].append(channel_name)
            for service_name in services:
                if service_name not in current["services"]:
                    current["services"].append(service_name)
            continue
        selected[key] = {
            "league": league,
            "date": event_date.isoformat(),
            "time": time_match.group(0),
            "timestamp": timestamp,
            "home": home,
            "away": away,
            "channels": channels,
            "services": services,
            "source": "FutbolenlaTV",
        }
    return sorted(selected.values(), key=lambda item: item["timestamp"])


def _read_state(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(value, dict):
            value.setdefault("fixtures", [])
            return value
    except (OSError, ValueError):
        pass
    return {"fixtures": []}


def _write_public(site: Path, state: dict[str, Any]) -> None:
    site.mkdir(parents=True, exist_ok=True)
    public = {
        "provider": "FutbolenlaTV",
        "updated_at": state.get("fetched_at"),
        "fixtures": state.get("fixtures", []),
    }
    (site / "external-broadcasts.json").write_text(
        json.dumps(public, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def update(site: Path, state_path: Path, now: int | None = None, max_age: int = MAX_AGE_SECONDS) -> dict[str, Any]:
    now = int(time.time()) if now is None else int(now)
    state = _read_state(state_path)
    fetched_at = state.get("fetched_at")
    if fetched_at:
        try:
            previous = datetime.fromisoformat(str(fetched_at).replace("Z", "+00:00")).timestamp()
        except ValueError:
            previous = 0
    else:
        previous = 0

    if state.get("schema_version") == 7 and previous and now - previous < max_age:
        _write_public(site, state)
        return {"fixtures": len(state.get("fixtures", [])), "cache_skipped": 1, "sources_ok": 0}

    fixture_path = site / "external-fixtures.json"
    try:
        external = json.loads(fixture_path.read_text(encoding="utf-8"))
        fixtures = external.get("fixtures", [])
    except (OSError, ValueError):
        fixtures = []

    grouped: dict[int, list[dict[str, Any]]] = {}
    for item in fixtures:
        try:
            league_id = int(item.get("league", {}).get("id"))
        except (TypeError, ValueError):
            continue
        if league_id in LEAGUES:
            grouped.setdefault(league_id, []).append(item)

    pages: dict[int, str] = {}
    errors: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            executor.submit(fetch_page, url): league_id
            for league_id, (_, url) in LEAGUES.items()
        }
        for future in as_completed(futures):
            league_id = futures[future]
            try:
                pages[league_id] = future.result()
            except Exception as error:
                errors[LEAGUES[league_id][0]] = f"{type(error).__name__}: {str(error)[:120]}"

    found: dict[str, dict[str, Any]] = {}
    parsed_counts: dict[str, int] = {}
    for league_id, page in pages.items():
        league_name = LEAGUES[league_id][0]
        schedule_rows = extract_schedule(page, league_name)
        parsed_counts[league_name] = len(schedule_rows)
        for row in schedule_rows:
            # Add the API-Football fixture ID where available, while allowing
            # FutbolenlaTV to supply future dates outside today's API window.
            best: tuple[int, dict[str, Any]] | None = None
            for item in grouped.get(league_id, []):
                teams = item.get("teams") or {}
                fixture_home = (teams.get("home") or {}).get("name") or ""
                fixture_away = (teams.get("away") or {}).get("name") or ""
                if not (
                    (normalize_team(fixture_home) == normalize_team(row["home"])
                     and normalize_team(fixture_away) == normalize_team(row["away"]))
                    or
                    (normalize_team(fixture_home) == normalize_team(row["away"])
                     and normalize_team(fixture_away) == normalize_team(row["home"]))
                ):
                    continue
                fixture_timestamp = int((item.get("fixture") or {}).get("timestamp") or 0)
                gap = abs(fixture_timestamp - int(row["timestamp"])) if fixture_timestamp else 10**12
                if gap <= 2 * 60 * 60 and (best is None or gap < best[0]):
                    best = (gap, item)
            if best:
                row["fixture_id"] = (best[1].get("fixture") or {}).get("id")
            row["source_url"] = LEAGUES[league_id][1]
            key = (
                f"{league_name}|{row['date']}|"
                f"{normalize_team(row['home'])}|{normalize_team(row['away'])}"
            )
            found[key] = row

    # Keep the last known successful source data if a provider is temporarily
    # unavailable. Only advance fetched_at when at least one source page loaded.
    if pages:
        retained = [
            item for item in state.get("fixtures", [])
            if isinstance(item, dict)
            and item.get("league") in (
                set(errors)
                | {name for name, count in parsed_counts.items() if count == 0}
            )
            and isinstance(item.get("timestamp"), (int, float))
            and now - 36 * 60 * 60 <= int(item["timestamp"]) <= now + 30 * 24 * 60 * 60
        ]
        merged = {
            f"{item.get('league')}|{item.get('date')}|{normalize_team(item.get('home', ''))}|{normalize_team(item.get('away', ''))}": item
            for item in [*retained, *found.values()]
        }
        state = {
            "schema_version": 7,
            "fetched_at": datetime.fromtimestamp(now, timezone.utc).isoformat(),
            "fixtures": sorted(merged.values(), key=lambda item: (item["timestamp"], item["league"])),
            "source_errors": errors,
            "source_fixture_counts": parsed_counts,
        }
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif not state.get("fixtures"):
        state = {"fetched_at": None, "fixtures": [], "source_errors": errors}

    _write_public(site, state)
    return {
        "fixtures": len(state.get("fixtures", [])),
        "matched": len(found),
        "sources_ok": len(pages),
        "source_errors": len(errors),
        "source_fixture_counts": parsed_counts,
        "source_error_leagues": sorted(errors.keys()),
        "source_error_details": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    result = update(args.site, args.state)
    print("FutbolenlaTV: " + ", ".join(f"{key}={value}" for key, value in result.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

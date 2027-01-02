#!/usr/bin/env python3
"""Enrich Serie A, Bundesliga and Ligue 1 broadcasts from independent channel schedules.

Live Soccer TV is used only to add a DAZN linear channel when its channel-specific
schedule lists the exact fixture. Movistar Plus' official agenda is used only to
confirm its app/platform availability; it is never converted into a guessed dial.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from datetime import date, datetime, timedelta
from html import unescape
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

try:
    # Package import for unit tests and module execution.
    from .update_futbolenlatv_broadcasts import (
        Node,
        ScheduleParser,
        normalize_team,
    )
except ImportError:
    # Direct script execution from GitHub Actions (python scripts/....py).
    from update_futbolenlatv_broadcasts import (
        Node,
        ScheduleParser,
        normalize_team,
    )

MADRID = ZoneInfo("Europe/Madrid")
MAX_AGE_SECONDS = 45 * 60
USER_AGENT = (
    "Mozilla/5.0 (compatible; AureaTV/1.0; "
    "+https://github.com/nisansi/aurea-tv)"
)
CHANNEL_PAGES = {
    "DAZN 1": "https://www.livesoccertv.com/channels/dazn-1-spain/",
    "DAZN 2": "https://www.livesoccertv.com/channels/dazn-2-spain/",
    "DAZN 3": "https://www.livesoccertv.com/channels/dazn-3-spain/",
    "DAZN 4": "https://www.livesoccertv.com/channels/dazn-4-spain/",
}
# TVEpg publishes a separate, channel-specific schedule with programme titles
# such as "Serie A Calcio (T26/27): Roma - Frosinone". It complements LST,
# whose schedule pages can lag behind the current daily listings. The two feeds
# are merged only against an exact team pairing and a matching local calendar day.
TVEPG_CHANNEL_PAGES = {
    "DAZN 1": "https://tvepg.eu/en/spain/c/dazn-1",
    "DAZN 2": "https://tvepg.eu/en/spain/c/dazn-2",
    "DAZN 3": "https://tvepg.eu/en/spain/c/dazn-3",
    "DAZN 4": "https://tvepg.eu/en/spain/c/dazn-4",
}
MOVISTAR_URL = "https://www.movistarplus.es/deportes/programacion"
REPEAT_RE = re.compile(
    r"\b(repeat|replay|repeticion|repetición|highlights|resumen|on demand)\b",
    re.IGNORECASE,
)
TIME_RE = re.compile(r"(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d(?:\s*[ap]\.?m\.?)?(?!\d)")
DATE_NUMERIC_RE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{2}|20\d{2})(?!\d)")
MONTHS = {
    "jan": 1, "january": 1, "ene": 1, "enero": 1,
    "feb": 2, "february": 2, "febrero": 2,
    "mar": 3, "march": 3, "marzo": 3,
    "apr": 4, "april": 4, "abr": 4, "abril": 4,
    "may": 5, "mayo": 5,
    "jun": 6, "june": 6, "junio": 6,
    "jul": 7, "july": 7, "julio": 7,
    "aug": 8, "august": 8, "ago": 8, "agosto": 8,
    "sep": 9, "sept": 9, "september": 9, "septiembre": 9,
    "oct": 10, "october": 10, "octubre": 10,
    "nov": 11, "november": 11, "noviembre": 11,
    "dec": 12, "december": 12, "dic": 12, "diciembre": 12,
}
MONTH_PATTERN = "|".join(sorted(MONTHS, key=len, reverse=True))
DATE_WORD_RE = re.compile(
    rf"\b(?:(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
    rf"lunes|martes|miercoles|miércoles|jueves|viernes|sabado|sábado|domingo)"
    rf"[, ]+)?(\d{{1,2}})\s+({MONTH_PATTERN})(?:[, ]+(\d{{4}}))?\b",
    re.IGNORECASE,
)
DATE_WORD_RE_ALT = re.compile(
    rf"\b({MONTH_PATTERN})\s+(\d{{1,2}})(?:[, ]+(\d{{4}}))?\b",
    re.IGNORECASE,
)


def fetch_page(url: str, timeout: int = 20, retries: int = 2) -> str:
    last_error: Exception | None = None
    for attempt in range(retries):
        request = Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
                "Cache-Control": "no-cache",
            },
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}")
                return response.read(8 * 1024 * 1024).decode("utf-8", errors="replace")
        except Exception as error:
            last_error = error
            if attempt + 1 < retries:
                time.sleep(1.0 * (attempt + 1))
    if last_error:
        raise last_error
    raise RuntimeError("No se pudo descargar la agenda")


def _make_date(day: int, month: int, year: int | None, now: datetime) -> date | None:
    chosen_year = year or now.astimezone(MADRID).year
    try:
        candidate = date(chosen_year, month, day)
    except ValueError:
        return None
    if year is None:
        today = now.astimezone(MADRID).date()
        if (candidate - today).days > 180:
            candidate = candidate.replace(year=candidate.year - 1)
        elif (today - candidate).days > 180:
            candidate = candidate.replace(year=candidate.year + 1)
    return candidate


def _date_in_text(value: str, now: datetime) -> date | None:
    text = unescape(value or "").lower()
    numeric = DATE_NUMERIC_RE.search(text)
    if numeric:
        day, month, year = (int(part) for part in numeric.groups())
        if year < 100:
            year += 2000
        try:
            return date(year, month, day)
        except ValueError:
            return None
    match = DATE_WORD_RE.search(text)
    if match:
        day, month_name, year_text = match.groups()
        month = MONTHS.get(month_name.lower())
        if month:
            return _make_date(int(day), month, int(year_text) if year_text else None, now)
    match = DATE_WORD_RE_ALT.search(text)
    if match:
        month_name, day, year_text = match.groups()
        month = MONTHS.get(month_name.lower())
        if month:
            return _make_date(int(day), month, int(year_text) if year_text else None, now)
    return None


def _date_context(node: Node, now: datetime) -> date | None:
    current = node
    while current.parent is not None:
        parent = current.parent
        try:
            index = parent.children.index(current)
        except ValueError:
            index = len(parent.children)
        for sibling in reversed(parent.children[:index]):
            text = sibling.text() if isinstance(sibling, Node) else str(sibling)
            found = _date_in_text(text, now)
            if found:
                return found
        current = parent
    return None


def _split_match_label(label: str, allow_dash: bool = False) -> tuple[str, str] | None:
    text = " ".join(unescape(label or "").replace("\xa0", " ").split())
    text = re.sub(r"^(?:jornada\s+\d+\s*:\s*|matchday\s+\d+\s*:\s*)", "", text, flags=re.I)
    patterns = [r"\s+(?:vs?\.?|versus)\s+"]
    if allow_dash:
        patterns.append(r"\s*[–—-]\s*")
    for pattern in patterns:
        parts = re.split(pattern, text, maxsplit=1, flags=re.I)
        if len(parts) == 2:
            home, away = (part.strip(" \t:|") for part in parts)
            if home and away and len(home) < 70 and len(away) < 70:
                return home, away
    return None


def _anchor_label(node: Node) -> str:
    return node.text().strip() or node.attrs.get("title", "").strip() or node.attrs.get("aria-label", "").strip()


def extract_tvepg_channel_schedule(
    html: str, channel: str, now: datetime | None = None
) -> list[dict[str, Any]]:
    """Extract exact fixtures from TVEpg's channel-specific daily listings."""
    now = now or datetime.now(MADRID)
    parser = ScheduleParser()
    parser.feed(html)
    rows: dict[str, dict[str, Any]] = {}

    for anchor in (node for node in parser.root.walk() if node.tag == "a"):
        label = _anchor_label(anchor)
        # TVEpg labels its event links with the time and competition prefix.
        label = re.sub(r"^\s*(?:[01]?\d|2[0-3]):[0-5]\d\s*", "", label)
        competition_match = re.match(
            r"^(serie\s+a(?:\s+calcio)?|bundesliga|ligue\s*1)(?:\s*\([^)]*\))?\s*:",
            label, flags=re.IGNORECASE,
        )
        competition = competition_match.group(1).lower() if competition_match else ""
        league = ("Serie A" if competition.startswith("serie") else
                  "Bundesliga" if competition == "bundesliga" else
                  "Ligue 1" if competition.startswith("ligue") else None)
        label = re.sub(
            r"^(?:serie\s+a(?:\s+calcio)?|bundesliga|ligue\s*1)"
            r"(?:\s*\([^)]*\))?\s*:\s*",
            "",
            label,
            flags=re.IGNORECASE,
        )
        pair = _split_match_label(label, allow_dash=True)
        if not pair:
            continue

        event_date = _date_context(anchor, now)
        if event_date is None:
            continue
        home, away = pair
        key = "|".join((event_date.isoformat(), normalize_team(home), normalize_team(away)))
        rows[key] = {
            "home": home,
            "away": away,
            "date": event_date.isoformat(),
            "channel": channel,
            "league": league,
            "source": "TVEpg.eu",
            "source_url": TVEPG_CHANNEL_PAGES[channel],
        }
    return list(rows.values())


def extract_channel_schedule(html: str, channel: str, now: datetime | None = None) -> list[dict[str, Any]]:
    """Read live fixtures from one channel-specific DAZN schedule page."""
    now = now or datetime.now(MADRID)
    parser = ScheduleParser()
    parser.feed(html)
    rows: dict[str, dict[str, Any]] = {}

    for anchor in (node for node in parser.root.walk() if node.tag == "a"):
        pair = _split_match_label(_anchor_label(anchor))
        if not pair:
            continue

        container: Node | None = anchor
        selected: Node | None = None
        selected_text = ""
        while container is not None:
            text = container.text()
            match_anchors = [
                candidate for candidate in container.walk()
                if candidate.tag == "a" and _split_match_label(_anchor_label(candidate))
            ]
            if TIME_RE.search(text) and len(match_anchors) == 1 and len(text) <= 900:
                selected = container
                selected_text = text
                break
            container = container.parent

        if selected is None or REPEAT_RE.search(selected_text):
            continue
        if re.search(r"\b(pay per view|pago por evento)\b", selected_text, re.I):
            continue

        event_date = _date_context(selected, now)
        home, away = pair
        key = "|".join((str(event_date or ""), normalize_team(home), normalize_team(away)))
        rows[key] = {
            "home": home,
            "away": away,
            "date": event_date.isoformat() if event_date else None,
            "channel": channel,
            "source": "Live Soccer TV",
            "source_url": CHANNEL_PAGES[channel],
        }
    return list(rows.values())


MOVISTAR_SHORT_DAY_RE = re.compile(
    r"\b(?:lun(?:es)?|mar(?:tes)?|mi[eé](?:rcoles)?|jue(?:ves)?|"
    r"vie(?:rnes)?|s[aá]b(?:ado)?|dom(?:ingo)?)\.?\s+(\d{1,2})\b",
    re.IGNORECASE,
)
MOVISTAR_RELATIVE_DAY_RE = re.compile(r"\b(hoy|mañana|manana|ayer)\b", re.IGNORECASE)
MOVISTAR_MONTH_DAY_RE = re.compile(
    rf"\b(\d{{1,2}})\s+({MONTH_PATTERN})(?:[, ]+(\d{{4}}))?\b",
    re.IGNORECASE,
)


def _movistar_day(value: str, now: datetime) -> date | None:
    text = unescape(value or "").lower()
    relative = MOVISTAR_RELATIVE_DAY_RE.search(text)
    if relative:
        today = now.astimezone(MADRID).date()
        term = relative.group(1).lower()
        return today + timedelta(days={"hoy": 0, "mañana": 1, "manana": 1, "ayer": -1}[term])

    full = _date_in_text(text, now)
    if full:
        return full

    month_match = MOVISTAR_MONTH_DAY_RE.search(text)
    if month_match:
        day_number, month_name, year_text = month_match.groups()
        month = MONTHS.get(month_name.lower())
        if month:
            return _make_date(
                int(day_number), month, int(year_text) if year_text else None, now
            )

    short_day = MOVISTAR_SHORT_DAY_RE.search(text)
    if not short_day:
        return None
    day_number = int(short_day.group(1))
    today = now.astimezone(MADRID).date()
    # Movistar often writes "dom 3" or "mié 6" without month/year.
    # Choose the closest plausible date in the current or adjacent month.
    candidates = []
    for offset in (-1, 0, 1):
        month_index = today.month - 1 + offset
        year = today.year + month_index // 12
        month = month_index % 12 + 1
        try:
            candidate = date(year, month, day_number)
        except ValueError:
            continue
        candidates.append(candidate)
    return min(candidates, key=lambda candidate: abs((candidate - today).days)) if candidates else None


def _movistar_context(anchor: Node, now: datetime) -> tuple[str | None, date | None, str | None]:
    league: str | None = None
    current = anchor
    card_text = ""
    while current.parent is not None:
        parent = current.parent
        try:
            index = parent.children.index(current)
        except ValueError:
            index = len(parent.children)

        jornada_links = [
            node for node in current.walk()
            if node.tag == "a"
            and re.search(r"\b(?:jornada|matchday)\s+\d+\s*:", _anchor_label(node), re.I)
        ]
        if len(jornada_links) == 1 and len(current.text()) <= 1400:
            pieces = [current.text()]
            # Movistar sometimes renders the date/time as sibling elements
            # immediately beside the match link instead of inside its card.
            # Only inspect following siblings up to the next match card.
            # Previous siblings belong to the previous programme and can
            # otherwise attach the wrong day/time to this fixture.
            for sibling in parent.children[index + 1:index + 6]:
                if isinstance(sibling, Node):
                    sibling_has_match = any(
                        node.tag == "a"
                        and re.search(r"\b(?:jornada|matchday)\s+\d+\s*:", _anchor_label(node), re.I)
                        for node in sibling.walk()
                    )
                    if sibling_has_match:
                        break
                    sibling_text = sibling.text()
                else:
                    # HTMLParser stores bare text between tags as strings;
                    # Movistar currently places the date/time exactly here.
                    sibling_text = str(sibling)
                if len(sibling_text) <= 180 and (
                    TIME_RE.search(sibling_text) or _movistar_day(sibling_text, now)
                ):
                    pieces.append(sibling_text)
            candidate_text = " ".join(piece for piece in pieces if piece)
            if TIME_RE.search(candidate_text) and _movistar_day(candidate_text, now):
                card_text = candidate_text

        if league is None:
            for sibling in reversed(parent.children[:index]):
                if not isinstance(sibling, Node):
                    continue
                heading = sibling.text()
                if re.search(r"\bf[uú]tbol\b", heading, re.I):
                    if re.search(r"\bserie\s+a\b", heading, re.I):
                        league = "Serie A"
                    elif re.search(r"\bbundesliga\b", heading, re.I):
                        league = "Bundesliga"
                    elif re.search(r"\bligue\s*1\b", heading, re.I):
                        league = "Ligue 1"
                    else:
                        league = "__other__"
                    break
                if re.search(
                    r"\b(baloncesto|liga endesa|euroliga|eurocup|rugby|tenis|golf|"
                    r"motor|f1|motogp|p[aá]del|ciclismo|ciclocross|"
                    r"baloncesto femenino|liga femenina)\b",
                    heading,
                    re.I,
                ):
                    # Every new sport section resets the previous football
                    # competition, preventing e.g. basketball rows from
                    # inheriting the last Ligue 1 heading.
                    league = "__other__"
                    break
        if league is not None and card_text:
            break
        current = parent

    event_date = _movistar_day(card_text, now) if card_text else None
    time_match = TIME_RE.search(card_text) if card_text else None
    program_time = time_match.group(0).strip() if time_match else None
    if program_time:
        program_time = re.sub(r"\s+", "", program_time).rstrip("hH")
    return (league if league in {"Serie A", "Bundesliga", "Ligue 1"} else None), event_date, program_time


def extract_movistar_matches(
    html: str, now: datetime | None = None
) -> list[dict[str, Any]]:
    """Extract named fixtures, competition and programme date/time from Movistar cards."""
    now = now or datetime.now(MADRID)
    parser = ScheduleParser()
    parser.feed(html)
    rows: dict[str, dict[str, Any]] = {}
    for anchor in (node for node in parser.root.walk() if node.tag == "a"):
        label = _anchor_label(anchor)
        if not re.search(r"\b(?:jornada|matchday)\s+\d+\s*:", label, re.I):
            continue
        pair = _split_match_label(label, allow_dash=True)
        if not pair:
            continue
        home, away = pair
        league, event_date, program_time = _movistar_context(anchor, now)
        # Ignore other Movistar competitions: this adapter is dedicated to
        # Serie A, Bundesliga and Ligue 1 only.
        if league not in {"Serie A", "Bundesliga", "Ligue 1"}:
            continue
        key = "|".join((
            league,
            event_date.isoformat() if event_date else "",
            normalize_team(home),
            normalize_team(away),
        ))
        rows[key] = {
            "league": league,
            "date": event_date.isoformat() if event_date else None,
            "program_time": program_time,
            "home": home,
            "away": away,
            "source": "Movistar Plus+",
            "source_url": MOVISTAR_URL,
        }
    return list(rows.values())


def _same_pair(left_home: str, left_away: str, right_home: str, right_away: str) -> bool:
    return (
        normalize_team(left_home) == normalize_team(right_home)
        and normalize_team(left_away) == normalize_team(right_away)
    )


def _find_target(fixtures: list[dict[str, Any]], home: str, away: str,
                 event_date: str | None = None,
                 league: str | None = None) -> dict[str, Any] | None:
    eligible = [
        item for item in fixtures
        if not league or str(item.get("league", "")).casefold() == league.casefold()
    ]
    direct = [
        item for item in eligible
        if _same_pair(home, away, str(item.get("home", "")), str(item.get("away", "")))
    ]
    reverse = [
        item for item in eligible
        if _same_pair(home, away, str(item.get("away", "")), str(item.get("home", "")))
    ]
    candidates = direct or reverse
    if event_date:
        try:
            target_day = date.fromisoformat(event_date)
        except ValueError:
            target_day = None
        if target_day:
            narrowed = []
            for item in candidates:
                fixture_day = item.get("date")
                if not fixture_day and isinstance(item.get("timestamp"), (int, float)):
                    fixture_day = datetime.fromtimestamp(int(item["timestamp"]), MADRID).date().isoformat()
                try:
                    current_day = date.fromisoformat(str(fixture_day))
                except (TypeError, ValueError):
                    continue
                if abs((current_day - target_day).days) <= 1:
                    narrowed.append(item)
            if narrowed:
                candidates = narrowed
            elif candidates:
                return None
    return candidates[0] if len(candidates) == 1 else None


def _append_unique(row: dict[str, Any], field: str, value: str) -> bool:
    values = row.setdefault(field, [])
    if not isinstance(values, list):
        values = []
        row[field] = values
    if value in values:
        return False
    values.append(value)
    return True


def merge_enrichments(base: list[dict[str, Any]], channel_rows: list[dict[str, Any]],
                      movistar_rows: list[dict[str, Any]]) -> dict[str, Any]:
    movistar_matches = 0
    movistar_calendar_fixtures = 0
    matched_fixture_keys: set[tuple[str, str, str, str]] = set()
    channel_assignments: list[dict[str, str]] = []
    seen_assignments: set[tuple[str, str, str, str, str, str]] = set()
    channel_source_matches: dict[str, int] = {}
    for candidate in movistar_rows:
        league = candidate.get("league")
        event_date = candidate.get("date")
        target = _find_target(
            base, candidate["home"], candidate["away"], event_date
        )
        if target is None and league in {"Serie A", "Bundesliga", "Ligue 1"} and event_date:
            # Keep official calendar announcements even when the narrower
            # FutbolenlaTV list does not include that future round yet.
            # No kickoff is fabricated: the browser must join this date-only
            # row to a real ESPN/API fixture before showing it.
            key = "|".join((
                str(league), str(event_date),
                normalize_team(candidate["home"]), normalize_team(candidate["away"]),
            ))
            existing = next((
                row for row in base
                if row.get("_movistar_key") == key
            ), None)
            if existing is None:
                target = {
                    "league": league,
                    "date": event_date,
                    "program_time": candidate.get("program_time"),
                    "home": candidate["home"],
                    "away": candidate["away"],
                    "channels": [],
                    "services": [],
                    "sources": [],
                    "source": "Movistar Plus+",
                    "source_url": candidate["source_url"],
                    "_movistar_key": key,
                }
                base.append(target)
                movistar_calendar_fixtures += 1
            else:
                target = existing

        if target is None:
            continue
        added = _append_unique(target, "services", "Movistar Plus+")
        if added:
            movistar_matches += 1
        sources = target.setdefault("sources", [])
        if "Movistar Plus+" not in sources:
            sources.append("Movistar Plus+")
        target["movistar_source_url"] = candidate["source_url"]
        if candidate.get("program_time"):
            target["program_time"] = candidate["program_time"]


    for candidate in channel_rows:
        target = _find_target(
            base, candidate["home"], candidate["away"], candidate.get("date"),
            candidate.get("league"),
        )
        if target is None:
            continue
        source_name = str(candidate.get("source") or "Live Soccer TV")
        channel_source_matches[source_name] = channel_source_matches.get(source_name, 0) + 1
        _append_unique(target, "channels", candidate["channel"])
        fixture_key = (
            str(target.get("league") or candidate.get("league") or ""),
            str(target.get("date") or candidate.get("date") or ""),
            normalize_team(str(target.get("home", candidate["home"]))),
            normalize_team(str(target.get("away", candidate["away"]))),
        )
        matched_fixture_keys.add(fixture_key)
        assignment_key = (*fixture_key, str(candidate["channel"]), source_name)
        if assignment_key not in seen_assignments:
            seen_assignments.add(assignment_key)
            channel_assignments.append({
                "league": fixture_key[0],
                "date": fixture_key[1],
                "home": str(target.get("home", candidate["home"])),
                "away": str(target.get("away", candidate["away"])),
                "channel": str(candidate["channel"]),
                "source": source_name,
            })
        sources = target.setdefault("sources", [])
        if source_name not in sources:
            sources.append(source_name)
        target["channel_source_url"] = candidate["source_url"]

    return {
        "dazn_linear_matches": len(matched_fixture_keys),
        "channel_assignments": channel_assignments,
        "movistar_app_matches": movistar_matches,
        "movistar_calendar_fixtures": movistar_calendar_fixtures,
        "channel_source_matches": channel_source_matches,
    }


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_public(site: Path, base: dict[str, Any], state: dict[str, Any]) -> None:
    public = dict(base)
    public["provider"] = "FutbolenlaTV + Live Soccer TV + TVEpg.eu + Movistar Plus+"
    public["alternative_sources"] = {
        "Live Soccer TV + TVEpg.eu": state.get("channel_counts", {}),
        "TVEpg.eu": state.get("tvepg_count", 0),
        "Movistar Plus+": state.get("movistar_count", 0),
    }
    public["fixtures"] = base.get("fixtures", [])
    (site / "external-broadcasts.json").write_text(
        json.dumps(public, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def update(site: Path, state_path: Path, now: int | None = None,
           max_age: int = MAX_AGE_SECONDS) -> dict[str, Any]:
    now_epoch = int(time.time()) if now is None else int(now)
    now_dt = datetime.fromtimestamp(now_epoch, MADRID)
    public_path = site / "external-broadcasts.json"
    base = _read_json(public_path, {"provider": "FutbolenlaTV", "fixtures": []})
    base_fixtures = base.get("fixtures", [])
    state = _read_json(state_path, {})
    fetched_at = state.get("fetched_at")
    try:
        age = now_epoch - datetime.fromisoformat(str(fetched_at).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        age = max_age + 1

    if state.get("schema_version") == 9 and age < max_age and isinstance(state.get("channel_rows"), list):
        channel_rows = state["channel_rows"]
        movistar_rows = state.get("movistar_rows", [])
        cache_skipped = 1
    else:
        errors: dict[str, str] = {}
        channel_rows_by_channel: dict[str, list[dict[str, Any]]] = {}
        tvepg_rows_by_channel: dict[str, list[dict[str, Any]]] = {}
        for channel, url in CHANNEL_PAGES.items():
            try:
                channel_rows_by_channel[channel] = extract_channel_schedule(
                    fetch_page(url), channel, now_dt
                )
            except Exception as error:
                errors[f"Live Soccer TV · {channel}"] = f"{type(error).__name__}: {str(error)[:120]}"
                channel_rows_by_channel[channel] = []
        for channel, url in TVEPG_CHANNEL_PAGES.items():
            try:
                tvepg_rows_by_channel[channel] = extract_tvepg_channel_schedule(
                    fetch_page(url), channel, now_dt
                )
            except Exception as error:
                errors[f"TVEpg.eu · {channel}"] = f"{type(error).__name__}: {str(error)[:120]}"
                tvepg_rows_by_channel[channel] = []

        try:
            movistar_rows = extract_movistar_matches(fetch_page(MOVISTAR_URL), now_dt)
        except Exception as error:
            errors["Movistar Plus+"] = f"{type(error).__name__}: {str(error)[:120]}"
            movistar_rows = []

        channel_rows = [
            row for rows in channel_rows_by_channel.values() for row in rows
        ] + [
            row for rows in tvepg_rows_by_channel.values() for row in rows
        ]
        channel_counts = {
            channel: len(channel_rows_by_channel.get(channel, []))
            + len(tvepg_rows_by_channel.get(channel, []))
            for channel in CHANNEL_PAGES
        }
        state = {
            "schema_version": 9,
            "fetched_at": datetime.fromtimestamp(now_epoch, MADRID).isoformat(),
            "channel_rows": channel_rows,
            "movistar_rows": movistar_rows,
            "channel_counts": channel_counts,
            "tvepg_count": sum(len(rows) for rows in tvepg_rows_by_channel.values()),
            "movistar_count": len(movistar_rows),
            "source_errors": errors,
        }
        _write_state(state_path, state)
        cache_skipped = 0

    # Start from current FutbolenlaTV data on every build; this ensures the
    # alternative cache never restores an old broadcast row over fresh EPG data.
    base = _read_json(public_path, {"provider": "FutbolenlaTV", "fixtures": []})
    base_fixtures = [dict(item) for item in base.get("fixtures", []) if isinstance(item, dict)]
    merged = merge_enrichments(base_fixtures, channel_rows, movistar_rows)
    # Publish the enriched copies, not the untouched objects read from disk.
    base["fixtures"] = base_fixtures
    _write_public(site, base, state)
    return {
        "base_fixtures": len(base_fixtures),
        "channel_rows": len(channel_rows),
        "tvepg_rows": state.get("tvepg_count", 0),
        "movistar_rows": len(movistar_rows),
        **merged,
        "cache_skipped": cache_skipped,
        "source_errors": state.get("source_errors", {}),
        "channel_counts": state.get("channel_counts", {}),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    result = update(args.site, args.state)
    print("Alternative broadcast sources: " + ", ".join(f"{key}={value}" for key, value in result.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

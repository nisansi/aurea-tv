#!/usr/bin/env python3
"""Refresh API-Football lineups into a public, key-free JSON file for Áurea TV.

The API key is read only from the Actions environment. It is never written to
the generated JSON, cache state, stdout, or repository.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

API_BASE = "https://v3.football.api-sports.io"
TIMEZONE = ZoneInfo("Europe/Madrid")
ALLOWED_LEAGUES = {
    2: "UEFA Champions League",
    3: "UEFA Europa League",
    39: "Premier League",
    40: "Championship",
    61: "Ligue 1",
    78: "Bundesliga",
    135: "Serie A",
    140: "LaLiga",
    141: "LaLiga 2",
    143: "Copa del Rey",
    307: "Saudi Pro League",
    848: "UEFA Conference League",
}
MAX_FIXTURE_IDS = 1
EXTERNAL_LEAGUES = {61: "Ligue 1", 78: "Bundesliga", 135: "Serie A"}
MATCH_RETENTION_SECONDS = 5 * 24 * 60 * 60
ATTEMPT_COOLDOWN_SECONDS = 45 * 60


def _describe_api_errors(errors: Any, api_key: str = "") -> str:
    if isinstance(errors, dict):
        names = {str(key).strip().lower() for key in errors}
        if names & {"token", "apikey", "api_key", "authorization", "auth"}:
            return "credencial o suscripción no válida; revisa la clave y que el plan Free esté activado"
        if names & {"requests", "rate_limit", "limit"}:
            return "cuota o límite de peticiones alcanzado"
        if "plan" in names:
            detail = errors.get("plan")
            if isinstance(detail, (list, tuple)):
                detail = "; ".join(str(item) for item in detail)
            detail = " ".join(str(detail or "").split())
            if api_key:
                detail = detail.replace(api_key, "[clave oculta]")
            detail = re.sub(r"(?i)bearer\s+\S+|[A-Za-z0-9_-]{32,}", "[dato oculto]", detail)
            detail = detail[:180]
            return "restricción del plan informada por API-Football" + (": " + detail if detail else "")
        if names:
            return "parámetros rechazados: " + ", ".join(sorted(names))
    return "respuesta de error del proveedor"


def _api_get(endpoint: str, params: dict[str, Any], api_key: str) -> dict[str, Any]:
    url = f"{API_BASE}/{endpoint.lstrip('/')}?{urlencode(params)}"
    request = Request(
        url,
        headers={
            "x-apisports-key": api_key,
            "Accept": "application/json",
            "User-Agent": "AureaTV-Lineups/1.0",
        },
    )
    try:
        with urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        # Never include request headers or the API key in error output.
        raise RuntimeError(f"API-Football devolvió HTTP {exc.code}") from None
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"No se pudo consultar API-Football ({type(exc).__name__})") from None

    errors = payload.get("errors")
    if errors and errors not in ({}, [], None):
        raise RuntimeError("API-Football: " + _describe_api_errors(errors, api_key))
    if not isinstance(payload.get("response"), list):
        raise RuntimeError("Respuesta de API-Football con formato inesperado")
    return payload


def _clean_player(row: Any) -> dict[str, Any] | None:
    if not isinstance(row, dict):
        return None
    player = row.get("player") if isinstance(row.get("player"), dict) else row
    player_id = player.get("id")
    name = player.get("name")
    if not name or not isinstance(name, str):
        return None
    grid = player.get("grid")
    return {
        "id": player_id if isinstance(player_id, int) else None,
        "name": name.strip(),
        "number": player.get("number") if isinstance(player.get("number"), (int, str)) else None,
        "pos": str(player.get("pos") or "").strip().upper(),
        "grid": str(grid).strip() if grid else None,
    }


def clean_lineups(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    """Keep the official API-Football lineup fields needed by the UI."""
    result = []
    for item in fixture.get("lineups") or []:
        if not isinstance(item, dict):
            continue
        team = item.get("team") or {}
        if not isinstance(team, dict) or not team.get("id") or not team.get("name"):
            continue
        starters = [_clean_player(x) for x in item.get("startXI") or []]
        substitutes = [_clean_player(x) for x in item.get("substitutes") or []]
        starters = [x for x in starters if x]
        substitutes = [x for x in substitutes if x]
        if not starters:
            continue
        coach = item.get("coach") or {}
        result.append({
            "team": {
                "id": team.get("id"),
                "name": str(team.get("name")),
                "logo": team.get("logo") if isinstance(team.get("logo"), str) else "",
            },
            "formation": str(item.get("formation") or ""),
            "coach": {
                "id": coach.get("id") if isinstance(coach, dict) else None,
                "name": coach.get("name") if isinstance(coach, dict) else "",
                "photo": coach.get("photo") if isinstance(coach, dict) and isinstance(coach.get("photo"), str) else "",
            },
            "startXI": starters,
            "substitutes": substitutes,
        })
    return result


def _fixture_record(item: dict[str, Any]) -> dict[str, Any] | None:
    fixture = item.get("fixture") or {}
    teams = item.get("teams") or {}
    league = item.get("league") or {}
    home = teams.get("home") or {}
    away = teams.get("away") or {}
    fixture_id = fixture.get("id")
    timestamp = fixture.get("timestamp")
    if not isinstance(fixture_id, int) or not isinstance(timestamp, (int, float)):
        return None
    if not home.get("id") or not home.get("name") or not away.get("id") or not away.get("name"):
        return None
    league_id = league.get("id")
    return {
        "fixture": {
            "id": fixture_id,
            "date": fixture.get("date") or "",
            "timestamp": int(timestamp),
            "status": (fixture.get("status") or {}).get("short", ""),
            "elapsed": (fixture.get("status") or {}).get("elapsed"),
            "venue": (fixture.get("venue") or {}).get("name", ""),
        },
        "league": {
            "id": league_id,
            "name": league.get("name") or ALLOWED_LEAGUES.get(league_id, ""),
            "season": league.get("season"),
        },
        "teams": {
            "home": {"id": home.get("id"), "name": home.get("name"), "logo": home.get("logo") or ""},
            "away": {"id": away.get("id"), "name": away.get("name"), "logo": away.get("logo") or ""},
        },
        "goals": {
            "home": (item.get("goals") or {}).get("home"),
            "away": (item.get("goals") or {}).get("away"),
        },
    }


def _fixture_dates(now: int) -> list[str]:
    # API-Football's date filter uses its default UTC timezone because the
    # Free plan rejects an explicit timezone parameter.
    utc_date = datetime.fromtimestamp(now, timezone.utc).date()
    return [
        utc_date.isoformat(),
        (utc_date + timedelta(days=1)).isoformat(),
    ]


def _recent_sync(state: dict[str, Any], now: int, cooldown_seconds: int = 50 * 60) -> bool:
    value = state.get("last_successful_sync")
    if not isinstance(value, str) or not value:
        return False
    try:
        last_sync = datetime.fromisoformat(value)
        if last_sync.tzinfo is None:
            last_sync = last_sync.replace(tzinfo=TIMEZONE)
        return 0 <= now - int(last_sync.timestamp()) < cooldown_seconds
    except (ValueError, OverflowError):
        return False


def _read_state(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"schema": 1, "matches": [], "attempts": {}}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"schema": 1, "matches": [], "attempts": {}}
    if not isinstance(value, dict):
        return {"schema": 1, "matches": [], "attempts": {}}
    value.setdefault("matches", [])
    value.setdefault("attempts", {})
    value.setdefault("league_fixtures", [])
    return value


def update_state(state: dict[str, Any], fixtures: list[dict[str, Any]], now: int) -> list[int]:
    """Return eligible fixture IDs, favouring matches closest to kick-off."""
    cached = {
        int(m.get("fixture", {}).get("id")): m
        for m in state.get("matches", [])
        if isinstance(m, dict) and isinstance(m.get("fixture", {}).get("id"), int)
    }
    attempts = state.setdefault("attempts", {})
    candidates = []
    for record in fixtures:
        fixture = record["fixture"]
        fixture_id = fixture["id"]
        kickoff = fixture["timestamp"]
        if kickoff < now - 48 * 60 * 60 or kickoff > now + 36 * 60 * 60:
            continue
        old = cached.get(fixture_id)
        if old and len(old.get("lineups") or []) >= 2:
            continue
        last_attempt = int(attempts.get(str(fixture_id), 0) or 0)
        if now - last_attempt < ATTEMPT_COOLDOWN_SECONDS:
            continue
        # Live fixtures first, then soonest upcoming, then recently completed.
        status = fixture.get("status")
        if isinstance(status, dict):
            status = status.get("short", "")
        live = status in {"1H", "HT", "2H", "ET", "BT", "P"}
        priority = (0, abs(kickoff - now)) if live else (1 if kickoff >= now else 2, abs(kickoff - now))
        candidates.append((priority, fixture_id))
    candidates.sort(key=lambda x: x[0])
    selected = [fixture_id for _, fixture_id in candidates[:MAX_FIXTURE_IDS]]
    for fixture_id in selected:
        attempts[str(fixture_id)] = now
    return selected


def merge_details(state: dict[str, Any], response: list[dict[str, Any]], now: int) -> int:
    matches = {
        int(m["fixture"]["id"]): m
        for m in state.get("matches", [])
        if isinstance(m, dict) and isinstance(m.get("fixture"), dict) and isinstance(m["fixture"].get("id"), int)
    }
    updated = 0
    for item in response:
        record = _fixture_record(item)
        if not record:
            continue
        fixture_id = record["fixture"]["id"]
        lineups = clean_lineups(item)
        if lineups:
            record["lineups"] = lineups
            matches[fixture_id] = record
            updated += 1
        elif fixture_id in matches:
            # Keep previously confirmed lineups when the provider temporarily
            # returns an empty response while a match is being updated.
            pass
    state["matches"] = sorted(
        [
            value for value in matches.values()
            if now - MATCH_RETENTION_SECONDS <= value["fixture"]["timestamp"] <= now + MATCH_RETENTION_SECONDS
        ],
        key=lambda value: value["fixture"]["timestamp"],
    )
    state["updated_at"] = datetime.fromtimestamp(now, TIMEZONE).isoformat()
    return updated


def write_public_file(site: Path, state: dict[str, Any]) -> None:
    site.mkdir(parents=True, exist_ok=True)
    public = {
        "provider": "API-Football",
        "updated_at": state.get("updated_at"),
        "matches": state.get("matches", []),
    }
    target = site / "lineups.json"
    target.write_text(json.dumps(public, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def write_public_league_fixtures(site: Path, state: dict[str, Any]) -> None:
    """Publish a key-free fixture calendar for the three external competitions.

    The fixtures come from the same date queries already used for lineups, so
    this does not add API requests or consume more of the Free-plan quota.
    """
    site.mkdir(parents=True, exist_ok=True)
    fixtures = [
        item for item in state.get("league_fixtures", [])
        if isinstance(item, dict)
        and item.get("league", {}).get("id") in EXTERNAL_LEAGUES
    ]
    public = {
        "provider": "API-Football",
        "updated_at": state.get("league_fixtures_updated_at"),
        "fixtures": fixtures,
    }
    target = site / "external-fixtures.json"
    target.write_text(
        json.dumps(public, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def refresh(site: Path, state_path: Path, api_key: str | None, now: int | None = None) -> dict[str, int]:
    now = int(time.time()) if now is None else int(now)
    state = _read_state(state_path)
    if not api_key:
        write_public_file(site, state)
        write_public_league_fixtures(site, state)
        print("API_FOOTBALL_KEY no está disponible; se conserva la caché y ESPN sigue como respaldo.")
        return {"fixtures_checked": 0, "matches_updated": 0, "cached_matches": len(state.get("matches", []))}

    madrid_now = datetime.fromtimestamp(now, TIMEZONE)
    has_external_calendar = bool(state.get("league_fixtures_updated_at"))
    if _recent_sync(state, now) and has_external_calendar:
        write_public_file(site, state)
        write_public_league_fixtures(site, state)
        print("API-Football omitido: ya se consultó durante los últimos 50 minutos; se reutiliza la caché.")
        return {
            "fixtures_checked": 0,
            "fixtures_requested": 0,
            "matches_updated": 0,
            "cached_matches": len(state.get("matches", [])),
            "cooldown_skipped": 1,
        }

    try:
        records = []
        # The account's API response rejected the optional from/to/timezone
        # filters. The documented date filter is sufficient and avoids those
        # unsupported parameters. Query today and tomorrow in Madrid.
        for fixture_date in _fixture_dates(now):
            fixtures_payload = _api_get(
                "fixtures",
                {"date": fixture_date},
                api_key,
            )
            for item in fixtures_payload["response"]:
                record = _fixture_record(item)
                if record and record["league"]["id"] in ALLOWED_LEAGUES:
                    records.append(record)

        # Persist an independent fixture calendar for Serie A, Bundesliga and Ligue 1.
        # This is generated from the same two date responses used below; no extra
        # API-Football requests are made for the sports calendar.
        league_fixtures = {
            record["fixture"]["id"]: record
            for record in records
            if record.get("league", {}).get("id") in EXTERNAL_LEAGUES
        }
        state["league_fixtures"] = sorted(
            league_fixtures.values(),
            key=lambda record: record["fixture"]["timestamp"],
        )
        state["league_fixtures_updated_at"] = madrid_now.isoformat()

        selected = update_state(state, records, now)
        updated = 0
        if selected:
            detail_payload = _api_get("fixtures", {"id": selected[0]}, api_key)
            updated = merge_details(state, detail_payload["response"], now)
        else:
            state["updated_at"] = madrid_now.isoformat()
        state["last_successful_sync"] = madrid_now.isoformat()
        state["last_error"] = None
    except RuntimeError as exc:
        # The site should remain deployable even if this optional provider is
        # temporarily unavailable. The last confirmed lineups remain intact.
        state["last_error"] = str(exc)
        print(f"AVISO: {exc}. Se conservan las alineaciones previamente guardadas.")
        updated = 0
        selected = []

    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    write_public_file(site, state)
    write_public_league_fixtures(site, state)
    return {
        "fixtures_checked": len(locals().get("records", [])),
        "external_league_fixtures": len(state.get("league_fixtures", [])),
        "fixtures_requested": len(locals().get("selected", [])),
        "matches_updated": updated,
        "cached_matches": len(state.get("matches", [])),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    result = refresh(args.site, args.state, (os.environ.get("API_FOOTBALL_KEY") or "").strip())
    print("API-Football lineups: " + ", ".join(f"{key}={value}" for key, value in result.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Consistent per-source EPG health timestamps and persistent run history."""
from __future__ import annotations

import argparse
import json
import math
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HISTORY_FIELDS = ("last_attempt_at", "last_checked_at", "last_success_at", "last_error")
MAX_HISTORY_BYTES = 2 * 1024 * 1024


def _valid_timestamp(value: object) -> bool:
    """Accept finite numeric timestamps, excluding booleans."""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    return isinstance(value, float) and math.isfinite(value)



def urlopen_with_retry(request, timeout: int = 30, attempts: int = 3,
                       base_delay: float = 0.5, opener=None):
    """Retry transient network errors and HTTP 429/5xx with short backoff."""
    if attempts < 1:
        raise ValueError("attempts debe ser al menos 1")
    open_request = opener or urllib.request.urlopen
    last_error = None
    for attempt in range(attempts):
        try:
            return open_request(request, timeout=timeout)
        except urllib.error.HTTPError as exc:
            if exc.code != 429 and not 500 <= exc.code < 600:
                raise
            last_error = exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
        if attempt + 1 < attempts:
            time.sleep(base_delay * (2 ** attempt))
    raise last_error



def read_response_limited(response, max_bytes: int) -> bytes:
    """Read an HTTP body with a hard size cap, including chunked responses."""
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes < 1:
        raise ValueError("max_bytes debe ser un entero positivo")
    headers = getattr(response, "headers", None)
    if headers is not None:
        raw_length = headers.get("Content-Length")
        if raw_length is not None:
            try:
                declared_length = int(raw_length)
            except (TypeError, ValueError):
                raise ValueError("Content-Length HTTP inválido") from None
            if declared_length < 0 or declared_length > max_bytes:
                raise ValueError(f"Respuesta HTTP supera el límite de {max_bytes} bytes")
    payload = response.read(max_bytes + 1)
    if len(payload) > max_bytes:
        raise ValueError(f"Respuesta HTTP supera el límite de {max_bytes} bytes")
    return payload


def _guide_path(package_dir: Path) -> Path:
    return Path(package_dir).resolve() / "dist" / "guide.json"


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(path)


def record_source_check(package_dir: Path, source_name: str, ok: bool,
                        error: str | None = None, now_ms: int | None = None) -> None:
    """Persist truthful attempt/success timestamps without erasing prior success."""
    guide_path = _guide_path(package_dir)
    if not guide_path.is_file():
        return
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    health = guide.setdefault("health", [])
    if not isinstance(health, list):
        health = []
    else:
        health = [item for item in health if isinstance(item, dict)]
    guide["health"] = health
    entry = next(
        (item for item in health if isinstance(item, dict) and item.get("name") == source_name),
        None,
    )
    if entry is None:
        entry = {"name": source_name}
        health.append(entry)

    stamp = now_ms if now_ms is not None else int(datetime.now(timezone.utc).timestamp() * 1000)
    previous_success = entry.get("last_success_at")
    entry["ok"] = bool(ok)
    entry["last_attempt_at"] = stamp
    entry["last_checked_at"] = stamp
    if ok:
        entry["last_success_at"] = stamp
        entry.pop("last_error", None)
    else:
        if previous_success is not None:
            entry["last_success_at"] = previous_success
        entry["last_error"] = str(error or "La fuente no devolvió datos válidos")[:500]

    _write_json(guide_path, guide)


def restore_source_history(package_dir: Path, history_path: Path) -> int:
    """Restore only timestamp metadata; never overwrite current run statistics."""
    guide_path = _guide_path(package_dir)
    if not guide_path.is_file() or not Path(history_path).is_file():
        return 0
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    try:
        history_file = Path(history_path)
        if history_file.stat().st_size > MAX_HISTORY_BYTES:
            # Health history is optional; an oversized cache is treated as unusable.
            return 0
        history_payload = json.loads(history_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        # A damaged optional cache must never block publication of a valid guide.
        return 0
    if not isinstance(history_payload, dict):
        return 0
    history = history_payload.get("sources", {})
    if not isinstance(history, dict):
        return 0
    health = guide.setdefault("health", [])
    if not isinstance(health, list):
        health = []
    else:
        health = [item for item in health if isinstance(item, dict)]
    guide["health"] = health
    restored = 0
    for name, saved in history.items():
        if not isinstance(name, str) or not name or not isinstance(saved, dict):
            continue
        entry = next(
            (item for item in health if isinstance(item, dict) and item.get("name") == name),
            None,
        )
        if entry is None:
            entry = {"name": name}
            health.append(entry)
        current_attempt = entry.get("last_attempt_at")
        saved_attempt = saved.get("last_attempt_at")
        for field in ("last_attempt_at", "last_checked_at", "last_success_at"):
            previous = entry.get(field)
            candidate = saved.get(field)
            if _valid_timestamp(candidate) and (
                not _valid_timestamp(previous) or candidate > previous
            ):
                entry[field] = candidate
        if isinstance(saved.get("last_error"), str) and (
            not _valid_timestamp(current_attempt)
            or not _valid_timestamp(saved_attempt)
            or saved_attempt > current_attempt
        ):
            entry["last_error"] = saved["last_error"][:500]
        restored += 1
    _write_json(guide_path, guide)
    return restored


def save_source_history(package_dir: Path, history_path: Path) -> int:
    """Persist source health timestamps so later workflow runs retain last success."""
    guide_path = _guide_path(package_dir)
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    sources = {}
    health = guide.get("health", [])
    if not isinstance(health, list):
        health = []
    for entry in health:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name")
        if not isinstance(name, str) or not name:
            continue
        saved = {}
        for field in ("last_attempt_at", "last_checked_at", "last_success_at"):
            value = entry.get(field)
            if _valid_timestamp(value):
                saved[field] = value
        error = entry.get("last_error")
        if isinstance(error, str):
            saved["last_error"] = error[:500]
        if saved:
            sources[name] = saved
    _write_json(Path(history_path), {"sources": sources})
    return len(sources)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("restore", "save"))
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--history", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "restore":
        count = restore_source_history(args.package, args.history)
        print(f"Historial EPG restaurado: {count} fuentes.")
    else:
        count = save_source_history(args.package, args.history)
        print(f"Historial EPG guardado: {count} fuentes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

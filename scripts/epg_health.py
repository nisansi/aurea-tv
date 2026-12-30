"""Consistent per-source EPG attempt and success timestamps."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


def record_source_check(package_dir: Path, source_name: str, ok: bool,
                        error: str | None = None, now_ms: int | None = None) -> None:
    """Persist truthful attempt/success timestamps without erasing prior success."""
    guide_path = Path(package_dir).resolve() / "dist" / "guide.json"
    if not guide_path.is_file():
        return
    guide = json.loads(guide_path.read_text(encoding="utf-8"))
    health = guide.setdefault("health", [])
    entry = next((item for item in health if item.get("name") == source_name), None)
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

    temporary = guide_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(guide, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(guide_path)

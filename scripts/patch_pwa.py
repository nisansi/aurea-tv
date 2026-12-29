#!/usr/bin/env python3
"""Apply a minimal, guarded foreground-only refresh fix to the packaged PWA."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = "function tick(){reminders();let t=Date.now();if(t-last>=2*hr)refresh();else if(stamp!==hm(t)+day(t))preserve6()}"
NEW = "function tick(){if(document.hidden)return;reminders();let t=Date.now();if(t-last>=2*hr)refresh();else if(stamp!==hm(t)+day(t))preserve6()}"


def patch_content(content: str) -> str:
    if content.count(NEW) == 1:
        return content
    count = content.count(OLD)
    if count != 1:
        raise ValueError(f"Se esperaba una única función tick sin parche; encontradas: {count}")
    return content.replace(OLD, NEW, 1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    target = args.package / "dist" / "index.html"
    original = target.read_text(encoding="utf-8")
    updated = patch_content(original)
    if updated != original:
        target.write_text(updated, encoding="utf-8")
        print("PWA: actualización EPG pausada en segundo plano; se reanuda al volver.")
    else:
        print("PWA: corrección de actualización en segundo plano ya aplicada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

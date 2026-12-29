#!/usr/bin/env python3
"""Ensure the packaged PWA refreshes EPG only while visible."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = "function tick(){reminders();let t=Date.now();if(t-last>=2*hr)refresh();else if(stamp!==hm(t)+day(t))preserve6()}"
SAFE = "function tick(){if(document.visibilityState!=='visible')return;reminders();let t=Date.now();if(t-last>=2*hr)refresh();else if(stamp!==hm(t)+day(t))preserve6()}"


def patch_content(content: str) -> str:
    if content.count(SAFE) == 1:
        return content
    count = content.count(OLD)
    if count != 1:
        raise ValueError(f"No se reconoce la función tick; patrón antiguo encontrado: {count}")
    return content.replace(OLD, SAFE, 1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    target = args.package / "dist" / "index.html"
    original = target.read_text(encoding="utf-8")
    updated = patch_content(original)
    if updated != original:
        target.write_text(updated, encoding="utf-8")
        print("PWA: actualización EPG pausada cuando la app no está visible.")
    else:
        print("PWA: actualización EPG en segundo plano ya está correctamente pausada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

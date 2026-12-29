#!/usr/bin/env python3
"""Add OpenEPG Spain as a non-destructive fourth XMLTV source."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_URLS = "urls=['https://raw.githubusercontent.com/davidmuma/EPG_dobleM/master/guiatv.xml.gz','https://epgshare01.online/epgshare01/epg_ripper_ES1.xml.gz','https://www.tdtchannels.com/epg/TV.xml']"
NEW_URLS = "urls=['https://raw.githubusercontent.com/davidmuma/EPG_dobleM/master/guiatv.xml.gz','https://epgshare01.online/epgshare01/epg_ripper_ES1.xml.gz','https://www.tdtchannels.com/epg/TV.xml','https://www.open-epg.com/files/spain.xml.gz']"
OLD_HEALTH = "health=[dict(name=k,ok=False,count=0) for k in ['EPG dobleM','EPGShare','TDTChannels']]"
NEW_HEALTH = "health=[dict(name=k,ok=False,count=0) for k in ['EPG dobleM','EPGShare','TDTChannels','OpenEPG España']]"


def patch_content(content: str) -> str:
    for old, new in ((OLD_URLS, NEW_URLS), (OLD_HEALTH, NEW_HEALTH)):
        if content.count(new) == 1:
            continue
        if content.count(old) != 1:
            raise ValueError(f"No se reconoce de forma segura la configuración XMLTV: {old[:36]}")
        content = content.replace(old, new, 1)
    if content.count(NEW_URLS) != 1 or content.count(NEW_HEALTH) != 1:
        raise ValueError("La configuración de OpenEPG no ha quedado aplicada de forma única")
    return content


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    target = args.package / "refresh.py"
    original = target.read_text(encoding="utf-8")
    updated = patch_content(original)
    if updated != original:
        target.write_text(updated, encoding="utf-8")
        print("EPG: OpenEPG España añadido como cuarta fuente XMLTV.")
    else:
        print("EPG: OpenEPG España ya está configurado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

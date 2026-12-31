#!/usr/bin/env python3
"""Regression checks for the luxury team-colour Match Center and Control Center removal."""
from __future__ import annotations
import argparse
import re
from pathlib import Path

def validate(package: Path) -> dict[str, int]:
    web = package / "dist"
    html = (web / "index.html").read_text(encoding="utf-8")
    js = (web / "signature.js").read_text(encoding="utf-8")
    css = (web / "match-center.css").read_text(encoding="utf-8")
    sw = (web / "sw.js").read_text(encoding="utf-8")
    assert "AUREA_MATCH_CENTER_LUXURY_V1" in js, "Falta el runtime de paleta dinámica"
    assert "AUREA_MATCH_CENTER_LUXURY_V1" in css, "Falta la estética luxury"
    for needle in ("mcTeamPalette", "mcApplyTeamPalette", "mcSafeHex", "mcRemoveControlCenter", "MutationObserver", "control-center", "centro-control", "function mcMatchHeader(m,s)", "AUREA_MATCH_CENTER_STANDINGS_V1", "mcLeagueTableWithZones", "mcStandingsEntries", "mcStandingConfig", "mcStandingZone", "relegation:[18,20]", "mc-standings-legend", "mc-standing-badge", "tbody tr", "mc-standing-row", "if(rows.length<8)return markup"):
        assert needle in js, f"Falta lógica de Match Center: {needle}"
    for needle in ("--mc-home-color", "--mc-away-color", "mc-team-bloom", "mc-possession-values>span", "--mc-possession", "mc-statistics:before", "AUREA_TACTICAL_PITCH_V2", "mc-pitch-statline", "mc-pitch-goal", "mc-pitch-legend", "aria-pressed", "prefers-reduced-motion:reduce", "@media(max-width:790px)", "AUREA_MATCH_CENTER_STANDINGS_V1", "#stats .mc-standings-legend", "#stats .mc-standing-row.mc-zone-champion", "#stats .mc-standing-row.mc-zone-ucl", "#stats .mc-standing-row.mc-zone-relegation"):
        assert needle in css, f"Falta regla visual: {needle}"
    assert 'class="mc-possession-ring" style="--mc-possession:' in js, "El porcentaje no alimenta el anillo"
    assert re.search(r"match-center\.css\?v=\d+", html), "Falta versión de CSS"
    assert "./match-center.css" in sw, "Falta el CSS en caché offline"
    cache = re.search(r"const CACHE='aurea-shell-v(\d+)'", sw)
    assert cache, "Caché PWA no reconocida"
    labels = re.findall(r'<(?:button|a)[^>]*>(.*?)</(?:button|a)>', html, re.I | re.S)
    assert not any(re.sub(r'<[^>]+>', '', x).strip().casefold() == "centro de control" for x in labels), "Centro de control sigue en el menú estático"
    return {"luxury_checks": 43, "cache_version": int(cache.group(1))}

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    print("Match Center Luxury validado: " + ", ".join(f"{k}={v}" for k, v in validate(args.package).items()))

if __name__ == "__main__":
    main()

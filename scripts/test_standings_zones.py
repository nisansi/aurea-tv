#!/usr/bin/env python3
"""Regression checks for accessible Áurea league-table qualification zones."""
from __future__ import annotations
import argparse, re
from pathlib import Path

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--package",type=Path,required=True)
    args=parser.parse_args()
    web=args.package/"dist"
    html=(web/"index.html").read_text(encoding="utf-8")
    js=(web/"plus.js").read_text(encoding="utf-8")
    sw=(web/"sw.js").read_text(encoding="utf-8")
    css=(web/"standings-zones.css").read_text(encoding="utf-8")
    assert 'standings-zones.css?v=' in html, "Falta el CSS de clasificación"
    assert 'AUREA_STANDINGS_ZONES_V1' in js, "No se instaló el decorador de clasificación"
    required_js=("configFor","champion","ucl","uclQual","uel","conference","promotionPlayoff","relegationPlayoff","relegation","MutationObserver","aria-label","aurea-standings-legend","aurea-zone-tag","Las plazas europeas definitivas pueden variar")
    for token in required_js: assert token in js, f"Falta soporte de zona: {token}"
    required_css=(".aurea-standings-legend",".aurea-zone--champion",".aurea-zone--ucl",".aurea-zone--ucl-qual",".aurea-zone--uel",".aurea-zone--conference",".aurea-zone--promotion",".aurea-zone--promotion-playoff",".aurea-zone--relegation-playoff",".aurea-zone--relegation",".aurea-zone-tag","prefers-reduced-motion")
    for token in required_css: assert token in css, f"Falta estilo de zona: {token}"
    assert "./standings-zones.css" in sw, "El CSS debe estar disponible sin conexión"
    cache=re.search(r"const CACHE='aurea-shell-v(\d+)'",sw)
    assert cache, "No se reconoce la versión de caché"
    print({"standings_zone_checks":len(required_js)+len(required_css)+4,"cache_version":int(cache.group(1))})

if __name__=="__main__":
    main()

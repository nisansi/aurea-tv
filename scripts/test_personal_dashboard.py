#!/usr/bin/env python3
"""Regression checks for the Mi Áurea dashboard and first-load skeletons."""
from __future__ import annotations
import argparse
from pathlib import Path


def validate(package: Path) -> dict[str, int]:
    web=package/"dist"
    js=(web/"plus.js").read_text(encoding="utf-8")
    html=(web/"index.html").read_text(encoding="utf-8")
    css=(web/"mi-aurea.css").read_text(encoding="utf-8")
    sw=(web/"sw.js").read_text(encoding="utf-8")
    layout=(web/"design-system.css").read_text(encoding="utf-8")
    checks={
        "personal_dashboard_root": "<div class=\"ma-dashboard\">" in js,
        "profile_badge": "ma-profile-badge" in js and "profile()" in js,
        "personal_metrics": all(x in js for x in ("ma-metrics","Canales favoritos","Equipos seguidos","En Quiero ver","Avisos guardados")),
        "favourite_channel_actions": "data-ch=\"'+i+'\"" in js and "data-star=\"'+attr(k)+'\"" in js,
        "favourite_team_actions": "data-star=\"'+attr(k)+'\"" in js and "Siguiendo" in js,
        "existing_personal_controls": "personal()" in js and "data-five" in js and "data-action" in js,
        "watchlist_and_programmes": "watching().includes(p.title)" in js and "data-cancel" in js,
        "saved_matches_maintained": "matches.filter(m=>follow(m)||has('m:'+m.start+m.home))" in js and "matchCard" in js,
        "first_load_skeleton_function": "function aureaLoadingSkeleton()" in html,
        "guide_skeleton_state": "aurea-skeleton-card" in html and "setAttribute('aria-busy','true')" in html,
        "page_skeleton_state": "ma-skeleton-dashboard" in html and "if(page===3)" in html and "aurea-skeleton-stage" in html,
        "render_loading_gate": "if(!data.updated){aureaLoadingSkeleton();return}" in html,
        "skeleton_cleanup": "removeAttribute('aria-busy')" in html,
        "redraw_skeleton_fallback": "if(!data.updated){aureaLoadingSkeleton();return}" in js and "removeAttribute('aria-busy');$('football')" in js,
        "dashboard_stylesheet_link": './mi-aurea.css?v=2' in html and bool(css.strip()),
        "dashboard_css_modules": all(x in css for x in (".ma-welcome", ".ma-metrics", ".ma-panel", ".ma-dashboard-grid", ".ma-alert-row")),
        "skeleton_css_motion": "@keyframes aurea-shimmer" in css and "prefers-reduced-motion:reduce" in css,
        "dashboard_layout_isolation": all(x in css for x in ("#extra .ma-dashboard section", "#extra .ma-dashboard b", "ma-personal-config .opts", "body[data-page=\"3\"] main>.intro")),
        "desktop_sidebar_geometry": all(x in layout for x in ("Desktop sidebar geometry", "width:var(--side)!important", "align-items:stretch!important", "flex:0 0 48px!important", "body.fold4 #pages{width:82px!important")),
        "mobile_bottom_navigation": all(x in layout for x in ("grid-template-columns:repeat(5,minmax(0,1fr))!important", "width:100%!important", "flex-direction:column!important", "bottom:calc(10px + env(safe-area-inset-bottom))!important")),
        "shared_surface_transparency": all(x in layout for x in ("Seamless scrolling canvas", "body.dark main", "body.dark #tv", "body.dark #football", "body.dark #extra", "background:transparent!important", "background-color:transparent!important")),
        "editorial_headings_transparent": all(x in layout for x in ("Editorial section headings are text, not cards", "body.dark .subhead", "background:transparent!important", "background-color:transparent!important", "box-shadow:none!important")),
        "service_worker_cache_bump": "aurea-shell-v33" in sw,
        "dashboard_offline_asset": "'./mi-aurea.css'" in sw,
    }
    failed=[k for k,v in checks.items() if not v]
    if failed: raise AssertionError("Faltan comprobaciones de Mi Áurea/Skeleton: "+", ".join(failed))
    return {"dashboard_checks":sum(checks.values()),"existing_entrypoints":5}


def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--package",type=Path,required=True);a=p.parse_args()
    stats=validate(a.package);print("Mi Áurea validado: "+", ".join(f"{k}={v}" for k,v in stats.items()));return 0
if __name__=="__main__": raise SystemExit(main())

#!/usr/bin/env python3
"""Static smoke checks for the packaged Áurea PWA shell and responsive layout."""
from __future__ import annotations

import argparse
import ast
import json
import re
from html.parser import HTMLParser
from pathlib import Path


class ResourceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.resources: list[str] = []
        self.page_language: str | None = None
        self.viewport: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag == "html":
            self.page_language = attrs.get("lang")
        if tag == "meta" and attrs.get("name", "").casefold() == "viewport":
            self.viewport = attrs.get("content")
        if tag == "script" and attrs.get("src"):
            self.resources.append(str(attrs["src"]))
        if tag == "link" and attrs.get("href"):
            rel = attrs.get("rel", "")
            if isinstance(rel, str) or rel:
                self.resources.append(str(attrs["href"]))


def validate(package: Path) -> dict[str, int]:
    web = package / "dist"
    index_path = web / "index.html"
    sw_path = web / "sw.js"
    manifest_path = web / "manifest.json"
    for path in (index_path, sw_path, manifest_path):
        if not path.is_file():
            raise AssertionError(f"Falta recurso PWA obligatorio: {path}")

    html = index_path.read_text(encoding="utf-8")
    sw = sw_path.read_text(encoding="utf-8")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    parser = ResourceParser()
    parser.feed(html)

    if parser.page_language != "es":
        raise AssertionError("El documento debe declarar lang=\"es\"")
    viewport = parser.viewport or ""
    if "width=device-width" not in viewport or "viewport-fit=cover" not in viewport:
        raise AssertionError("Falta un viewport responsive compatible con safe areas")

    resources = [re.split(r"[?#]", url, maxsplit=1)[0] for url in parser.resources]
    missing = [url for url in resources if url.startswith("./") and not (web / url[2:]).is_file()]
    if missing:
        raise AssertionError("Recursos locales referenciados que no existen: " + ", ".join(missing))

    styles = "\n".join(p.read_text(encoding="utf-8") for p in web.glob("*.css"))
    design_system = web / "design-system.css"
    if not design_system.is_file() or "./design-system.css?v=8" not in html:
        raise AssertionError("El Design System compartido debe existir y estar enlazado")
    design_css = design_system.read_text(encoding="utf-8")
    design_tokens = (
        "--aurea-font:", "--aurea-radius-md:", "--aurea-shadow-card:",
        "--aurea-motion:", "--aurea-content-width:", "--aurea-bg:",
        "--aurea-surface:", "--aurea-accent:",
    )
    missing_tokens = [token for token in design_tokens if token not in design_css]
    if missing_tokens:
        raise AssertionError("Faltan tokens del Design System: " + ", ".join(missing_tokens))
    premium_tokens = (
        "--aurea-success:", "--aurea-warning:", "--aurea-danger:",
        "--aurea-info:", "--aurea-cinema:", "--aurea-sport:",
        "--aurea-movies:", "--aurea-series:", "--aurea-kids:",
        "--aurea-documentary:", "--aurea-glass:", "--aurea-glow:",
    )
    missing_premium = [token for token in premium_tokens if token not in design_css]
    if missing_premium:
        raise AssertionError("Faltan tokens de color semántico/premium: " + ", ".join(missing_premium))
    atmosphere_checks = {
        "ambient_background_layers": "radial-gradient(ellipse at 12% 0%" in design_css and "radial-gradient(ellipse at 92% 18%" in design_css,
        "dark_premium_atmosphere": "body.dark{\n  --aurea-glass:rgba(17,25,32,.88)" in design_css,
        "glass_header": "header{\n  background:var(--aurea-glass)" in design_css,
        "reduced_motion_safe_hover": "@media(hover:hover) and (prefers-reduced-motion:no-preference)" in design_css,
    }
    failed_atmosphere = [name for name, ok in atmosphere_checks.items() if not ok]
    if failed_atmosphere:
        raise AssertionError("Faltan acabados de identidad premium: " + ", ".join(failed_atmosphere))

    navigation_checks = {
        "premium_header_flex_layout": "header nav{" in design_css and "display:flex;" in design_css and "justify-content:space-between;" in design_css,
        "brand_lockup": ".brand{" in design_css and "display:inline-flex;" in design_css and "letter-spacing:.17em;" in design_css,
        "clock_capsule": "header #clock{" in design_css and "border-radius:999px;" in design_css and "font-weight:650;" in design_css,
        "premium_pages_surface": "#pages{" in design_css and "backdrop-filter:blur(18px) saturate(135%);" in design_css,
        "active_navigation_indicator": "#pages button.on::after{" in design_css and "background:var(--aurea-accent);" in design_css,
        "mobile_horizontal_navigation": "@media(max-width:790px)" in design_css and "overflow-x:auto;" in design_css and "scroll-snap-type:x proximity;" in design_css,
        "compact_small_phone_header": "@media(max-width:380px)" in design_css and "header nav{gap:6px}" in design_css,
    }
    failed_navigation = [name for name, ok in navigation_checks.items() if not ok]
    if failed_navigation:
        raise AssertionError("Faltan mejoras de cabecera/navegación: " + ", ".join(failed_navigation))

    epg_checks = {
        "guide_editorial_heading": "#tv .intro{" in design_css and "font-size:clamp(34px,4.2vw,50px);" in design_css,
        "filter_toolbar": "#tv .bar{" in design_css and "backdrop-filter:blur(16px) saturate(130%);" in design_css,
        "semantic_filter_pills": "#cats button.on,#subs button.on,#leagues button.on{" in design_css,
        "responsive_programme_grid": "#cards{" in design_css and "repeat(auto-fit,minmax(min(100%,330px),1fr))" in design_css,
        "programme_card_hierarchy": "#cards article .item{" in design_css and "#cards article .date{" in design_css,
        "current_programme_emphasis": "#cards article .item.active,#cards article .item.on{" in design_css,
        "progress_indicators": "#cards article progress" in design_css and "::-webkit-progress-value" in design_css,
        "horizontal_time_navigation": "#tv .timeRow{" in design_css and "overscroll-behavior-x:contain;" in design_css,
        "time_axis_controls": "#tv .axis button{" in design_css and "#tv .axis button.on{" in design_css,
        "epg_coverage_status": "#epg-status{font-weight:700;color:var(--aurea-accent)}" in design_css,
        "mobile_single_column_guide": "@media(max-width:790px)" in design_css and "#cards{grid-template-columns:1fr;" in design_css,
        "dark_epg_parity": "body.dark #cards article .item.active" in design_css and "rgba(215,176,107,.13)" in design_css,
    }
    failed_epg = [name for name, ok in epg_checks.items() if not ok]
    if failed_epg:
        raise AssertionError("Faltan mejoras de la guía EPG: " + ", ".join(failed_epg))

    aesthetic_refresh_checks = {
        "ambient_glass_and_depth": all(x in design_css for x in ("--aurea-glass-strong:", "--aurea-card-depth:", "body::before{", "backdrop-filter:blur(22px) saturate(150%)")),
        "premium_hero_home": all(x in design_css for x in (".cover{", ".cover::after{", "#deck6 h3{", "min-height:clamp(300px,42vw,520px)")),
        "premium_home_tiles": all(x in design_css for x in (".tile img{", ".tile::after{", "transform:scale(1.035)", "border-radius:var(--aurea-radius-lg)")),
        "epg_timeline_redesign": all(x in design_css for x in ("#tv .timeRow{", "#tv .timeRow>button.on", "#cards article .item.active", "#cards article progress{")),
        "cinema_card_framing": all(x in design_css for x in ("#extra .tile img{", "aspect-ratio:16/9", "object-fit:cover", "body.cinema-mode main")),
        "back_to_top_refinement": all(x in design_css for x in ("#backTop", ".back-to-top", "backdrop-filter:blur(14px) saturate(140%)")),
        "responsive_cinematic_layout": all(x in design_css for x in ("@media(max-width:790px)", "@media(max-width:420px)", ".cover{min-height:clamp(250px,68vw,390px);")),
    }
    failed_aesthetic = [name for name, ok in aesthetic_refresh_checks.items() if not ok]
    if failed_aesthetic:
        raise AssertionError("Faltan mejoras estéticas seleccionadas: " + ", ".join(failed_aesthetic))

    programme_cover_checks = {
        "guide_cover_uses_landscape_frame": "#cards article .cover{" in design_css and "aspect-ratio:16/9;" in design_css and "min-height:0;" in design_css,
        "programme_artwork_fills_frame": "#cards article .cover .photo{" in design_css and "object-fit:cover!important;" in design_css and "max-width:none;" in design_css,
        "programme_artwork_keeps_responsive_ratio": "@media(max-width:790px)" in design_css and "#cards article .cover{" in design_css,
    }
    failed_cover = [name for name, ok in programme_cover_checks.items() if not ok]
    if failed_cover:
        raise AssertionError("Las portadas de emisiones no se adaptan al marco: " + ", ".join(failed_cover))

    page_background_checks = {
        "guide_page_reveals_ambient_background": "Main navigation pages must reveal the ambient body background" in design_css and "body.dark #tv" in design_css,
        "guide_cards_grid_is_transparent": "body.dark #tv #cards{" in design_css and "background:transparent!important;" in design_css,
        "guide_grid_transparency_overrides_opaque_surface": design_css.rfind("Guide TV: #cards is a layout grid") > design_css.rfind("body.dark #tv,body.dark #football,body.dark #extra,body.dark #cards"),
        "channel_cards_keep_individual_surface": "body.dark #cards article{background:var(--card)!important" in design_css,
    }
    failed_page_background = [name for name, ok in page_background_checks.items() if not ok]
    if failed_page_background:
        raise AssertionError("El fondo general no se integra con los paneles: " + ", ".join(failed_page_background))

    player_checks = {
        "cinematic_video_stage": "video{" in design_css and "aspect-ratio:16/9;" in design_css and "object-fit:contain;" in design_css and "background:#05080c;" in design_css,
        "panel_premium_surface": "#panel{" in design_css and "border-radius:24px;" in design_css and "backdrop-filter:blur(24px) saturate(145%);" in design_css,
        "embedded_player_compatibility": "#panel iframe,dialog iframe{" in design_css and "aspect-ratio:16/9;" in design_css,
        "close_control_refinement": "#panel button.close{" in design_css and "min-width:40px;" in design_css,
        "native_fullscreen_support": "video:fullscreen{" in design_css and "video:-webkit-full-screen{" in design_css,
        "player_control_surfaces": "#panel .player-controls,#panel .controls,dialog .player-controls{" in design_css,
        "dark_player_surface": "body.dark #panel{" in design_css and "rgba(8,13,19,.98)" in design_css,
        "mobile_player_layout": "@media(max-width:790px)" in design_css and "#panel video,dialog video,video{" in design_css and "max-height:62vh;" in design_css,
        "reduced_motion_player_safety": "@media(prefers-reduced-motion:reduce)" in design_css and "#panel video,dialog video,video{" in design_css,
    }
    failed_player = [name for name, ok in player_checks.items() if not ok]
    if failed_player:
        raise AssertionError("Faltan mejoras del reproductor: " + ", ".join(failed_player))

    for selector in ("#pages button.on", "#update:hover", "prefers-reduced-motion:reduce", "header nav{height:72px}"):
        if selector not in design_css:
            raise AssertionError(f"Falta una regla visual compartida: {selector}")

    menu_contrast_checks = {
        "menu_uses_theme_surface": "#pages{background:var(--card)!important;color:var(--ink);border-color:var(--line)}" in design_css,
        "menu_selected_item_contrast": "#pages button.on{background:var(--wash)!important;color:var(--gold)!important" in design_css,
        "dark_menu_has_opaque_surface": "body.dark #pages{background:#171a19!important;color:#fff9e9" in design_css,
        "dark_menu_selected_item": "body.dark #pages button.on{background:#29352f!important;color:#f0d39a!important" in design_css,
    }
    global_theme_checks = {
        "dark_body_and_content_surfaces": "body.dark,body.dark main,body.dark #tv,body.dark #football,body.dark #extra{background-color:var(--paper)!important;color:var(--ink)!important}" in design_css,
        "dark_cards_and_controls": "body.dark header,body.dark article,body.dark .scroll,body.dark .empty" in design_css,
        "dark_selected_filters": "body.dark .active,body.dark #subs .on,body.dark #leagues .on" in design_css,
        "dark_text_and_muted_content": "body.dark small,body.dark time,body.dark .muted" in design_css,
    }
    content_surface_checks = {
        "guide_cards_follow_theme": "body.dark #cards article{background:var(--card)!important;color:var(--ink)!important;border-color:var(--line)!important}" in design_css,
        "guide_sections_follow_theme": "body.dark #cards article section,body.dark #cards article details" in design_css,
        "filter_groups_follow_theme": "body.dark .controls button,body.dark .controls select,body.dark .pill" in design_css,
        "selected_filters_follow_theme": "body.dark .controls button.on,body.dark .pill.on" in design_css,
    }
    failed_surfaces = [name for name, ok in content_surface_checks.items() if not ok]
    if failed_surfaces:
        raise AssertionError("Las superficies principales no siguen el tema: " + ", ".join(failed_surfaces))
    failed_global = [name for name, ok in global_theme_checks.items() if not ok]
    if failed_global:
        raise AssertionError("El tema oscuro no cubre todo el contenido: " + ", ".join(failed_global))

    failed_menu = [name for name, ok in menu_contrast_checks.items() if not ok]
    if failed_menu:
        raise AssertionError("Faltan correcciones de contraste del menú: " + ", ".join(failed_menu))

    tablet_checks = {
        "tablet_two_column_layout": "@media(min-width:791px) and (max-width:1024px)" in design_css and "#cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}" in design_css,
        "tablet_header_compaction": "header nav{height:68px;gap:9px}" in design_css,
        "small_phone_header": "@media(max-width:380px)" in design_css,
        "touch_target_floor": "#pages button,#update,#theme,.quick3 button,#cats button,#subs button,#leagues button,#load{min-height:44px}" in design_css,
        "card_width_safety": "article{min-width:0}" in design_css,
    }
    failed_tablet = [name for name, ok in tablet_checks.items() if not ok]
    if failed_tablet:
        raise AssertionError("Faltan mejoras tablet/móvil: " + ", ".join(failed_tablet))

    mobile_checks = {
        "mobile_breakpoint": "@media(max-width:790px)" in styles,
        "safe_area_bottom": "env(safe-area-inset-bottom)" in styles,
        "touch_navigation": "min-height:54px" in styles,
        "keyboard_focus": "button:focus-visible" in styles,
        "reduced_motion": "prefers-reduced-motion:reduce" in styles,
    }
    failed = [name for name, ok in mobile_checks.items() if not ok]
    if failed:
        raise AssertionError("Faltan reglas responsive/accesibles: " + ", ".join(failed))

    for element_id in ("epg-missing", "epg-source-list"):
        pattern = rf'<small id="{re.escape(element_id)}"[^>]*>'
        match = re.search(pattern, html)
        if not match:
            raise AssertionError(f"No existe el panel #{element_id}")
        style = re.search(r'style="([^"]*)"', match.group(0))
        declarations = style.group(1) if style else ""
        for required in ("max-height:min(65vh,480px)", "overflow:auto", "overscroll-behavior:contain"):
            if required not in declarations:
                raise AssertionError(f"#{element_id} no conserva {required}")

    assets_match = re.search(r"assets\s*=\s*(\[[^]]*\])", sw, re.S)
    if not assets_match:
        raise AssertionError("No se encuentra la lista de recursos del Service Worker")
    try:
        assets = ast.literal_eval(assets_match.group(1))
    except (ValueError, SyntaxError) as exc:
        raise AssertionError("La lista de recursos del Service Worker no es legible") from exc
    missing_assets = [asset for asset in assets if not (web / (asset.removeprefix("./") or "index.html")).is_file()]
    if missing_assets:
        raise AssertionError("El Service Worker precachea recursos inexistentes: " + ", ".join(missing_assets))
    if "./guide.json" not in assets:
        raise AssertionError("guide.json debe formar parte de la caché offline")
    if "./design-system.css" not in assets:
        raise AssertionError("design-system.css debe formar parte de la caché offline")
    if "X-Aurea-Stale" not in sw or "Cache-Control" not in sw:
        raise AssertionError("El fallback offline debe marcar guide.json como potencialmente desactualizada")

    icons = manifest.get("icons", [])
    if not icons:
        raise AssertionError("El manifiesto no declara iconos")
    for item in icons:
        src = str(item.get("src", "")).lstrip("./")
        if not src or not (web / src).is_file():
            raise AssertionError(f"Icono del manifiesto no disponible: {src!r}")

    return {
        "local_references": len(resources),
        "service_worker_assets": len(assets),
        "manifest_icons": len(icons),
        "mobile_accessibility_checks": sum(mobile_checks.values()),
        "tablet_responsive_checks": sum(tablet_checks.values()),
        "menu_contrast_checks": sum(menu_contrast_checks.values()),
        "global_theme_checks": sum(global_theme_checks.values()),
        "content_surface_checks": sum(content_surface_checks.values()),
        "premium_palette_checks": len(premium_tokens),
        "ambient_identity_checks": sum(atmosphere_checks.values()),
        "premium_navigation_checks": sum(navigation_checks.values()),
        "epg_redesign_checks": sum(epg_checks.values()),
        "player_design_checks": sum(player_checks.values()),
        "aesthetic_refresh_checks": sum(aesthetic_refresh_checks.values()),
        "epg_scroll_panels": 2,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    stats = validate(args.package)
    print("PWA layout validado: " + ", ".join(f"{key}={value}" for key, value in stats.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Apply Áurea TV's shared visual foundation to the packaged web app."""
from __future__ import annotations

import argparse
from pathlib import Path

CSS = r"""/* Áurea TV — Design System 1.7 · premium masthead and navigation */
:root{
  --aurea-font:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
  --aurea-display:Georgia,"Times New Roman",serif;
  --aurea-radius-xs:8px;--aurea-radius-sm:12px;--aurea-radius-md:16px;--aurea-radius-lg:22px;
  --aurea-control-height:44px;--aurea-content-width:1160px;
  --aurea-shadow-card:0 8px 28px rgba(34,27,13,.055);
  --aurea-shadow-float:0 18px 56px rgba(0,0,0,.18);
  --aurea-focus:0 0 0 3px color-mix(in srgb,var(--shine) 42%,transparent);
  --aurea-motion:180ms cubic-bezier(.2,.7,.2,1);
  --aurea-bg:var(--paper);--aurea-surface:var(--card);--aurea-text:var(--ink);
  --aurea-muted:var(--soft);--aurea-border:var(--line);--aurea-accent:var(--gold);
}
body{font-family:var(--aurea-font);letter-spacing:-.012em;line-height:1.5;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;accent-color:var(--aurea-accent);background:var(--aurea-bg);color:var(--aurea-text)}
body.dark{color-scheme:dark;--aurea-shadow-card:0 10px 32px rgba(0,0,0,.2)}
body,button,input,select,textarea{font-family:var(--aurea-font)}
main,nav{width:min(var(--aurea-content-width),91%)}
h1,h2,h3,.brand,.tile strong,#deck6 h3{font-family:var(--aurea-display)}
h1,h2,h3{line-height:1.12;text-wrap:balance}
header{background:color-mix(in srgb,var(--aurea-surface) 94%,transparent);backdrop-filter:saturate(140%) blur(16px)}
header nav{height:72px}
article,.scroll,.box5,.r5,#studio5>div{box-shadow:var(--aurea-shadow-card)}
article,.scroll,.box5,.r5{border-radius:var(--aurea-radius-md)}
button,select,label,.tile,.logos6 button,#panel{transition:background-color var(--aurea-motion),border-color var(--aurea-motion),color var(--aurea-motion),box-shadow var(--aurea-motion),transform var(--aurea-motion)}
button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible,[tabindex]:focus-visible{outline:2px solid var(--shine);outline-offset:3px;box-shadow:var(--aurea-focus)}
button:disabled{opacity:.48;cursor:not-allowed}
button:active:not(:disabled){transform:scale(.985)}
::selection{background:color-mix(in srgb,var(--shine) 35%,transparent);color:var(--ink)}
#clock{font-variant-numeric:tabular-nums;letter-spacing:.035em}
#pages{border-radius:0 0 var(--aurea-radius-sm) var(--aurea-radius-sm)}
#pages button{position:relative;gap:8px;border-radius:var(--aurea-radius-sm);min-height:var(--aurea-control-height);padding-inline:12px;font-weight:550}
#pages button.on{background:var(--wash);color:var(--gold)}
#pages button.on svg{color:var(--gold)}
#pages button:not(.on):hover{background:color-mix(in srgb,var(--wash) 65%,transparent)}
#pages button:focus-visible{z-index:1}
#theme{min-height:38px}
#update{min-height:38px;padding:7px 12px;border:1px solid var(--line);border-radius:999px}
#update:hover{background:var(--wash);border-color:var(--shine)}
#status{display:inline-block;margin-top:3px;line-height:1.45}
.controls button,.pill,.star,.network button,.controls select{border-radius:999px}
.controls button:hover,.pill:hover,.network button:hover,.logos6 button:hover{border-color:var(--shine)}
#panel{box-shadow:var(--aurea-shadow-float)}
#panel button.close{border-radius:999px}
input::placeholder,textarea::placeholder{color:var(--soft);opacity:.72}
label:focus-within,select:focus-visible{border-color:var(--shine)}
:where(.tile,article,.logos6 button,.r5){-webkit-tap-highlight-color:transparent}
#sources{line-height:1.75}
dialog{border-radius:var(--aurea-radius-lg);box-shadow:var(--aurea-shadow-float)}
@media(hover:hover) and (prefers-reduced-motion:no-preference){article:hover{border-color:color-mix(in srgb,var(--shine) 42%,var(--line))}.tile:hover{box-shadow:0 12px 30px rgba(0,0,0,.12)}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;transform:none!important}}
@media(max-width:790px){
  body{letter-spacing:0}
  header nav{height:64px;gap:8px}
  #pages button{min-height:48px;padding-inline:5px;border-radius:var(--aurea-radius-sm)}
  #pages button.on{background:var(--wash)}
  #pages button.on svg{color:var(--gold)}
  article{border-radius:var(--aurea-radius-sm)}
  #sources{padding-bottom:18px}
}
@media(min-width:791px) and (max-width:1024px){
  main,nav{width:min(960px,94%)}
  #cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
  header nav{height:68px;gap:9px}
  .brand{font-size:23px;letter-spacing:4px;gap:7px}
  .brand svg{width:36px;height:36px}
  #clock{font-size:15px}
  #pages{gap:clamp(10px,2vw,20px)}
  #pages button{min-height:44px;padding-inline:8px}
  .intro{gap:16px}
  h1{font-size:clamp(38px,5vw,50px)}
  .bar{gap:10px}
}
@media(max-width:380px){
  header nav{width:94%;gap:4px}
  .brand{font-size:18px;letter-spacing:3px;gap:3px}
  .brand svg{width:29px;height:29px}
  #clock{font-size:12px}
  #theme{margin-left:2px}
  #pages button{font-size:10px}
}
#pages button,#update,#theme,.quick3 button,#cats button,#subs button,#leagues button,#load{min-height:44px}
#pages button span{line-height:1.15}
#cards{align-items:stretch}
article{min-width:0}
/* Navigation contrast: keep the sidebar aligned with the active theme. */
#pages{background:var(--card)!important;color:var(--ink);border-color:var(--line)}
#pages button{color:var(--soft)}
#pages button svg{color:inherit}
#pages button.on{background:var(--wash)!important;color:var(--gold)!important;box-shadow:inset 0 0 0 1px var(--line)}
#pages button.on svg{color:var(--gold)!important}
body.dark #pages{background:#171a19!important;color:#fff9e9;border-color:#383d39}
body.dark #pages button{color:#c6c8c0}
body.dark #pages button.on{background:#29352f!important;color:#f0d39a!important;box-shadow:inset 0 0 0 1px #46574b}
body.dark #pages button.on svg{color:#f0d39a!important}
@media(max-width:790px){
  #pages{background:var(--card)!important;backdrop-filter:blur(22px) saturate(135%)}
  body.dark #pages{background:rgba(23,26,25,.97)!important}
}
/* Global theme parity: the entire app follows the same body theme as navigation. */
body.dark,body.dark main,body.dark #tv,body.dark #football,body.dark #extra{background-color:var(--paper)!important;color:var(--ink)!important}
body.dark header,body.dark article,body.dark .scroll,body.dark .empty,body.dark .box5,body.dark .r5,body.dark #panel,body.dark label,body.dark select,body.dark .controls button,body.dark .controls select,body.dark #subs button,body.dark #leagues button,body.dark #load{background-color:var(--card)!important;color:var(--ink)!important;border-color:var(--line)!important}
body.dark section,body.dark details,body.dark .item,body.dark .watch,body.dark td,body.dark th{border-color:var(--line)!important}
body.dark .active,body.dark #subs .on,body.dark #leagues .on,body.dark .controls button.on,body.dark .pill.on{background-color:var(--wash)!important;color:var(--gold)!important}
body.dark h1,body.dark h2:not(.cover h2),body.dark h3,body.dark p,body.dark .row,body.dark .date,body.dark #sources{color:var(--ink)}
body.dark small,body.dark time,body.dark .muted,body.dark .pitch{color:var(--soft)}
body.dark #splash{background:var(--paper)!important;color:var(--gold)!important}
/* Explicitly theme the primary guide surfaces and every control group. */
body.dark #tv,body.dark #football,body.dark #extra,body.dark #cards,body.dark .bar,body.dark .controls,body.dark .subhead,body.dark .network,body.dark .scroll,body.dark .timeRow,body.dark .timeRow>button,body.dark .timeRow>div:first-child,body.dark .axis button,body.dark #panel,body.dark dialog{background:var(--card)!important;color:var(--ink)!important;border-color:var(--line)!important}
body.dark #tv,body.dark #football,body.dark #extra{background:var(--paper)!important}
body.dark #cards article{background:var(--card)!important;color:var(--ink)!important;border-color:var(--line)!important}
body.dark #cards article section,body.dark #cards article details,body.dark #cards article .item{background:transparent!important;color:var(--ink)!important;border-color:var(--line)!important}
body.dark #cards article .row,body.dark #cards article .date,body.dark #cards article small,body.dark #cards article time{color:var(--soft)!important}
body.dark .controls button,body.dark .controls select,body.dark .pill,body.dark .network button,body.dark #cats button,body.dark #subs button,body.dark #leagues button{background:var(--card)!important;color:var(--ink)!important;border-color:var(--line)!important}
body.dark .controls button.on,body.dark .pill.on,body.dark .network button.on,body.dark #cats button.on,body.dark #subs button.on,body.dark #leagues button.on{background:var(--wash)!important;color:var(--gold)!important;border-color:var(--shine)!important}
body.dark input,body.dark textarea,body.dark select{color:var(--ink)!important;background-color:var(--card)!important}
body.dark #tv h1,body.dark #football h1,body.dark #extra h1,body.dark #tv h2,body.dark #football h2,body.dark #extra h2,body.dark #tv h3,body.dark #football h3,body.dark #extra h3,body.dark #tv p,body.dark #football p,body.dark #extra p{color:var(--ink)}
/* Áurea TV — premium atmosphere and semantic palette */
:root{
  --aurea-night:#0b1118;
  --aurea-night-soft:#111b25;
  --aurea-gold-soft:#f2d9a0;
  --aurea-success:#35b889;
  --aurea-success-bg:color-mix(in srgb,var(--aurea-success) 13%,var(--aurea-surface));
  --aurea-warning:#e7a943;
  --aurea-warning-bg:color-mix(in srgb,var(--aurea-warning) 14%,var(--aurea-surface));
  --aurea-danger:#e36b70;
  --aurea-danger-bg:color-mix(in srgb,var(--aurea-danger) 13%,var(--aurea-surface));
  --aurea-info:#6da9e8;
  --aurea-info-bg:color-mix(in srgb,var(--aurea-info) 13%,var(--aurea-surface));
  --aurea-cinema:#a78bfa;
  --aurea-sport:#55b7a4;
  --aurea-news:#6da9e8;
  --aurea-movies:#d99a62;
  --aurea-series:#a78bfa;
  --aurea-kids:#e7a4c7;
  --aurea-documentary:#7eaf83;
  --aurea-glass:color-mix(in srgb,var(--aurea-surface) 82%,transparent);
  --aurea-glow:color-mix(in srgb,var(--aurea-accent) 15%,transparent);
}
body{
  background-color:var(--aurea-bg);
  background-image:
    radial-gradient(ellipse at 12% 0%,color-mix(in srgb,var(--aurea-accent) 10%,transparent),transparent 38rem),
    radial-gradient(ellipse at 92% 18%,color-mix(in srgb,var(--aurea-info) 7%,transparent),transparent 34rem),
    linear-gradient(155deg,color-mix(in srgb,var(--aurea-bg) 96%,var(--aurea-night-soft)),var(--aurea-bg) 58%,color-mix(in srgb,var(--aurea-bg) 96%,var(--aurea-night)));
  background-attachment:fixed;
}
header{
  background:var(--aurea-glass);
  border-bottom:1px solid color-mix(in srgb,var(--aurea-border) 78%,transparent);
  box-shadow:0 10px 34px rgba(0,0,0,.045);
}
article,.scroll,.box5,.r5,#studio5>div{
  border:1px solid color-mix(in srgb,var(--aurea-border) 84%,transparent);
  box-shadow:var(--aurea-shadow-card);
}
article{
  background:color-mix(in srgb,var(--aurea-surface) 96%,transparent);
  overflow:hidden;
}
#pages{
  box-shadow:0 12px 34px rgba(0,0,0,.07);
}
#pages button.on{
  box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--aurea-accent) 24%,var(--aurea-border)),0 5px 16px color-mix(in srgb,var(--aurea-accent) 10%,transparent);
}
#update,#theme,.controls button,.pill,.network button{
  border:1px solid color-mix(in srgb,var(--aurea-border) 88%,transparent);
}
#update:hover,.controls button:hover,.pill:hover,.network button:hover{
  box-shadow:0 5px 16px color-mix(in srgb,var(--aurea-accent) 9%,transparent);
}
#panel,dialog{
  border:1px solid color-mix(in srgb,var(--aurea-border) 82%,transparent);
  background:var(--aurea-glass);
  backdrop-filter:blur(22px) saturate(145%);
}
body.dark{
  --aurea-glass:rgba(17,25,32,.88);
  --aurea-glow:rgba(226,190,121,.12);
  background-color:#0b1118;
  background-image:
    radial-gradient(ellipse at 12% 0%,rgba(206,166,91,.13),transparent 42rem),
    radial-gradient(ellipse at 92% 18%,rgba(83,137,166,.10),transparent 38rem),
    linear-gradient(155deg,#0b1118 0%,#101923 54%,#0b1118 100%);
}
body.dark header{
  background:rgba(14,21,28,.84);
  border-bottom-color:rgba(224,195,139,.13);
  box-shadow:0 12px 38px rgba(0,0,0,.2);
}
body.dark article,body.dark .scroll,body.dark .box5,body.dark .r5,body.dark #studio5>div{
  border-color:rgba(221,195,147,.12);
  box-shadow:0 12px 34px rgba(0,0,0,.18);
}
body.dark article{background:rgba(22,31,39,.94)}
body.dark #pages{box-shadow:0 14px 38px rgba(0,0,0,.28)}
body.dark #pages button.on{
  box-shadow:inset 0 0 0 1px rgba(229,192,126,.25),0 5px 18px rgba(218,179,111,.08);
}
body.dark #panel,body.dark dialog{
  background:rgba(18,26,34,.94);
  border-color:rgba(221,195,147,.16);
}
@media(hover:hover) and (prefers-reduced-motion:no-preference){
  article{transition:transform var(--aurea-motion),border-color var(--aurea-motion),box-shadow var(--aurea-motion)}
  article:hover{transform:translateY(-2px);box-shadow:0 15px 38px rgba(0,0,0,.09)}
  body.dark article:hover{box-shadow:0 17px 42px rgba(0,0,0,.26)}
}
@media(max-width:790px){
  body{background-attachment:scroll}
  article{overflow:visible}
}

/* Áurea TV — premium masthead and navigation */
header{
  position:relative;
  isolation:isolate;
}
header nav{
  display:flex;
  align-items:center;
  justify-content:space-between;
  min-height:72px;
  height:auto;
  gap:clamp(12px,2.2vw,26px);
  padding-block:9px;
}
.brand{
  display:inline-flex;
  align-items:center;
  flex:0 0 auto;
  gap:10px;
  color:var(--aurea-text);
  font-family:var(--aurea-display);
  font-size:clamp(21px,2vw,26px);
  font-weight:700;
  letter-spacing:.17em;
  line-height:1;
  text-decoration:none;
  white-space:nowrap;
  text-shadow:0 2px 18px var(--aurea-glow);
}
.brand svg{
  flex:0 0 auto;
  filter:drop-shadow(0 3px 10px var(--aurea-glow));
}
header #clock{
  display:inline-flex;
  align-items:center;
  justify-content:center;
  min-height:38px;
  padding:7px 13px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 84%,transparent);
  border-radius:999px;
  background:color-mix(in srgb,var(--aurea-surface) 82%,transparent);
  color:var(--aurea-muted);
  font-size:13px;
  font-weight:650;
  letter-spacing:.055em;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.28);
}
header #theme,header #update{
  display:inline-flex;
  align-items:center;
  justify-content:center;
  gap:8px;
  min-height:40px;
  padding:8px 14px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 84%,transparent);
  border-radius:999px;
  background:color-mix(in srgb,var(--aurea-surface) 88%,transparent);
  color:var(--aurea-text);
  font-size:12px;
  font-weight:650;
  letter-spacing:.015em;
  box-shadow:0 3px 12px rgba(0,0,0,.035);
}
header #theme:hover,header #update:hover{
  border-color:color-mix(in srgb,var(--aurea-accent) 48%,var(--aurea-border));
  background:color-mix(in srgb,var(--aurea-accent) 8%,var(--aurea-surface));
  box-shadow:0 7px 20px var(--aurea-glow);
}
#pages{
  display:flex;
  align-items:center;
  justify-content:center;
  gap:clamp(4px,.7vw,9px);
  width:min(var(--aurea-content-width),91%);
  margin:0 auto 22px;
  padding:7px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 82%,transparent);
  border-radius:18px;
  background:var(--aurea-glass);
  backdrop-filter:blur(18px) saturate(135%);
  box-shadow:0 10px 28px rgba(0,0,0,.055);
}
#pages button{
  position:relative;
  display:inline-flex;
  align-items:center;
  justify-content:center;
  flex:1 1 auto;
  gap:8px;
  min-width:max-content;
  min-height:46px;
  padding:9px clamp(10px,1.25vw,17px);
  border:1px solid transparent;
  border-radius:12px;
  color:var(--aurea-muted);
  font-size:13px;
  font-weight:650;
  letter-spacing:.005em;
  line-height:1.2;
  white-space:nowrap;
}
#pages button svg{
  width:17px;
  height:17px;
  flex:0 0 auto;
  opacity:.88;
}
#pages button.on{
  border-color:color-mix(in srgb,var(--aurea-accent) 24%,var(--aurea-border));
  background:linear-gradient(145deg,color-mix(in srgb,var(--aurea-accent) 15%,var(--aurea-surface)),color-mix(in srgb,var(--aurea-accent) 6%,var(--aurea-surface)));
  color:var(--aurea-accent);
  box-shadow:0 5px 16px var(--aurea-glow),inset 0 1px 0 rgba(255,255,255,.24);
}
#pages button.on::after{
  content:"";
  position:absolute;
  left:50%;
  bottom:3px;
  width:18px;
  height:2px;
  border-radius:999px;
  background:var(--aurea-accent);
  box-shadow:0 0 10px var(--aurea-glow);
  transform:translateX(-50%);
}
#pages button:not(.on):hover{
  border-color:color-mix(in srgb,var(--aurea-border) 72%,transparent);
  background:color-mix(in srgb,var(--aurea-accent) 6%,var(--aurea-surface));
  color:var(--aurea-text);
}
body.dark header #clock{
  background:rgba(23,33,42,.78);
  border-color:rgba(225,194,139,.15);
  color:#d5d4cb;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.035);
}
body.dark header #theme,body.dark header #update{
  background:rgba(24,34,43,.9);
  border-color:rgba(225,194,139,.16);
  color:#eee9dc;
  box-shadow:0 4px 14px rgba(0,0,0,.14);
}
body.dark header #theme:hover,body.dark header #update:hover{
  background:rgba(51,62,64,.92);
  border-color:rgba(226,190,121,.4);
}
body.dark #pages{
  background:rgba(17,26,34,.9);
  border-color:rgba(225,194,139,.13);
  box-shadow:0 14px 36px rgba(0,0,0,.22);
}
body.dark #pages button.on{
  background:linear-gradient(145deg,rgba(218,179,111,.18),rgba(218,179,111,.07));
  border-color:rgba(226,190,121,.26);
  color:#f0d39a;
  box-shadow:0 5px 18px rgba(218,179,111,.09),inset 0 1px 0 rgba(255,255,255,.05);
}
body.dark #pages button.on::after{background:#e8c783}
@media(min-width:791px) and (max-width:1024px){
  #pages{width:94%;gap:5px;padding:6px}
  #pages button{padding-inline:9px;font-size:12px}
  .brand{font-size:23px;letter-spacing:.14em}
}
@media(max-width:790px){
  header nav{
    width:94%;
    min-height:64px;
    height:auto;
    flex-wrap:wrap;
    gap:8px;
    padding-block:8px;
  }
  .brand{font-size:21px;letter-spacing:.14em;gap:7px}
  header #clock{margin-left:auto;min-height:36px;padding:6px 10px;font-size:12px}
  header #theme,header #update{min-height:38px;padding:7px 11px}
  #pages{
    width:94%;
    max-width:94%;
    justify-content:flex-start;
    flex-wrap:nowrap;
    overflow-x:auto;
    overflow-y:hidden;
    overscroll-behavior-x:contain;
    scrollbar-width:none;
    scroll-snap-type:x proximity;
    margin-bottom:16px;
    padding:6px;
  }
  #pages::-webkit-scrollbar{display:none}
  #pages button{
    flex:0 0 auto;
    min-height:46px;
    padding-inline:12px;
    scroll-snap-align:start;
  }
}
@media(max-width:380px){
  header nav{gap:6px}
  .brand{font-size:18px;letter-spacing:.11em;gap:5px}
  .brand svg{width:29px;height:29px}
  header #clock{font-size:11px;padding-inline:8px}
  header #theme,header #update{padding-inline:9px;font-size:11px}
  #pages button{padding-inline:10px;font-size:11px}
}


"""

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    web = args.package / "dist"
    index = web / "index.html"
    if not index.is_file():
        raise FileNotFoundError(f"No se encuentra la interfaz: {index}")
    css_path = web / "design-system.css"
    previous_css = css_path.read_text(encoding="utf-8") if css_path.is_file() else None
    css_changed = previous_css != CSS
    css_path.write_text(CSS, encoding="utf-8")
    html = index.read_text(encoding="utf-8")
    marker = '<link rel="stylesheet" href="./design-system.css?v=5">'
    for version in (1, 2, 3, 4):
        legacy_marker = f'<link rel="stylesheet" href="./design-system.css?v={version}">'
        if legacy_marker in html:
            html = html.replace(legacy_marker, marker, 1)
    if marker not in html:
        anchor = '<link rel="stylesheet" href="./elite.css">'
        if html.count(anchor) != 1:
            raise ValueError("No se reconoce el punto de inserción de estilos de Áurea")
        html = html.replace(anchor, anchor + marker, 1)
    index.write_text(html, encoding="utf-8")

    # The visual foundation must remain available when the PWA is offline.
    sw_path = web / "sw.js"
    sw = sw_path.read_text(encoding="utf-8")
    import re
    cache = re.search(r"(const CACHE='aurea-shell-v)(\d+)(')", sw)
    assets = re.search(r"\bassets\s*=\s*\[", sw)
    if not cache or not assets:
        raise ValueError("No se reconoce la caché ni la lista de recursos del Service Worker")
    has_asset = "./design-system.css" in sw
    if css_changed or not has_asset:
        version = int(cache.group(2)) + 1
        sw = sw[:cache.start(2)] + str(version) + sw[cache.end(2):]
        if not has_asset:
            assets = re.search(r"\bassets\s*=\s*\[", sw)
            sw = sw[:assets.end()] + "'./design-system.css'," + sw[assets.end():]
        sw_path.write_text(sw, encoding="utf-8")
    import subprocess, sys
    sports_patch = Path(__file__).with_name("patch_sports_center.py")
    sports_test = Path(__file__).with_name("test_sports_center.py")
    subprocess.run([sys.executable, str(sports_patch), "--package", str(args.package)], check=True)
    subprocess.run([sys.executable, str(sports_test), "--package", str(args.package)], check=True)
    match_patch = Path(__file__).with_name("patch_match_center.py")
    match_test = Path(__file__).with_name("test_match_center.py")
    subprocess.run([sys.executable, str(match_patch), "--package", str(args.package)], check=True)
    subprocess.run([sys.executable, str(match_test), "--package", str(args.package)], check=True)
    luxury_patch = Path(__file__).with_name("patch_match_center_luxury.py")
    luxury_test = Path(__file__).with_name("test_match_center_luxury.py")
    subprocess.run([sys.executable, str(luxury_patch), "--package", str(args.package)], check=True)
    subprocess.run([sys.executable, str(luxury_test), "--package", str(args.package)], check=True)
    # Downstream visual patches still use v5 as their stable insertion anchor.
    # Bump the final shared stylesheet URL only after all of them have completed.
    html = index.read_text(encoding="utf-8")
    final_marker = '<link rel="stylesheet" href="./design-system.css?v=6">'
    legacy_marker = '<link rel="stylesheet" href="./design-system.css?v=5">'
    if legacy_marker not in html:
        raise ValueError("No se encontró el enlace v5 del Design System tras aplicar los parches visuales")
    html = html.replace(legacy_marker, final_marker, 1)
    index.write_text(html, encoding="utf-8")

    print("Design System 1.7 aplicado: cabecera y navegación premium sobre identidad Áurea.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Repairs Mi Áurea's CSS isolation and page-specific loading placeholders."""
from pathlib import Path
import re

CSS_FIX = r"""
body[data-page="3"] main>.intro{display:none}
#extra .ma-dashboard{display:grid;grid-template-columns:minmax(0,1fr);gap:17px;width:100%;max-width:1120px;min-width:0;margin:8px auto 34px;padding:0;color:var(--aurea-text)}
#extra .ma-dashboard section{min-width:0;margin:0;border:0;border-bottom:0}
#extra .ma-dashboard h2,#extra .ma-dashboard h3{display:block;margin:0;font-family:var(--aurea-display);font-weight:600;line-height:1.2;letter-spacing:-.025em;text-transform:none}
#extra .ma-dashboard p{display:block;margin:0;color:var(--aurea-muted);font:400 12px/1.6 var(--aurea-font);letter-spacing:normal;text-transform:none}
#extra .ma-dashboard b{display:block;margin:0;padding:0;color:inherit;font:700 12px/1.3 var(--aurea-font);letter-spacing:normal;text-transform:none}
#extra .ma-dashboard small{font-family:var(--aurea-font);letter-spacing:normal;text-transform:none}
#extra .ma-dashboard button{font-family:var(--aurea-font);letter-spacing:normal;text-transform:none;line-height:1.35;white-space:normal}
#extra .ma-dashboard>section.ma-welcome{margin:0;padding:clamp(22px,4vw,38px);border:1px solid rgba(226,190,121,.23);border-radius:24px}
#extra .ma-dashboard .ma-welcome h2{margin:12px 0 8px;color:#f8f2e7;font-size:clamp(30px,4vw,46px);line-height:1.04;letter-spacing:-.045em}
#extra .ma-dashboard .ma-welcome p{color:#c1c6c6;font-size:13px;line-height:1.65}
#extra .ma-dashboard .ma-eyebrow{display:block;color:#c9a96f;font:800 10px/1.4 var(--aurea-font);letter-spacing:.16em;text-transform:uppercase}
#extra .ma-dashboard .ma-profile-badge{display:inline-flex;align-items:center;gap:10px;margin-top:18px;padding:8px 13px 8px 8px;border:1px solid rgba(231,203,151,.2);border-radius:999px;background:rgba(255,255,255,.065)}
#extra .ma-dashboard .ma-profile-badge small{display:block;color:#c7b38f;font-size:8px;letter-spacing:.12em}
#extra .ma-dashboard .ma-profile-badge b{display:block;color:#fff;font-size:12px}
#extra .ma-dashboard .ma-metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:11px}
#extra .ma-dashboard .ma-metric{display:grid;grid-template-columns:auto minmax(0,1fr);align-items:center;column-gap:11px;min-width:0;margin:0;padding:16px;border:1px solid var(--aurea-border);border-radius:16px;background:var(--aurea-surface)}
#extra .ma-dashboard .ma-metric>span{grid-row:span 2;display:grid;place-items:center;width:35px;height:35px;border-radius:12px;background:color-mix(in srgb,var(--aurea-accent) 13%,var(--aurea-surface));color:var(--aurea-accent);font-size:17px}
#extra .ma-dashboard .ma-metric>b{display:block;font:800 23px/1.1 var(--aurea-font);font-variant-numeric:tabular-nums;color:var(--aurea-text)}
#extra .ma-dashboard .ma-metric>small{display:block;margin-top:3px;color:var(--aurea-muted);font-size:10px}
#extra .ma-dashboard>section.ma-profile-tools{display:flex;align-items:center;justify-content:space-between;gap:18px;margin:0;padding:19px;border:1px solid var(--aurea-border);border-radius:19px;background:var(--aurea-surface)}
#extra .ma-dashboard .ma-profile-tools h3,#extra .ma-dashboard .ma-panel-heading h3{margin:6px 0 4px;color:var(--aurea-text);font-size:18px;line-height:1.2;letter-spacing:-.025em}
#extra .ma-dashboard .ma-profile-tools p,#extra .ma-dashboard .ma-panel-heading p{color:var(--aurea-muted);font-size:12px;line-height:1.55}
#extra .ma-dashboard .ma-action-row{display:flex;flex-wrap:wrap;gap:8px;min-width:0}
#extra .ma-dashboard .ma-action-row button{min-height:40px;padding:9px 13px;border:1px solid var(--aurea-border);border-radius:11px;background:var(--aurea-glass);color:var(--aurea-text);font-size:11px;font-weight:700}
#extra .ma-dashboard>section.ma-personal-config{display:block;margin:0;padding:16px 18px;border:1px solid var(--aurea-border);border-radius:17px;background:var(--aurea-surface)}
#extra .ma-dashboard .ma-personal-config .opts{display:grid;grid-template-columns:minmax(180px,1fr) auto;align-items:center;gap:10px 14px;width:100%;max-width:none;margin:0;padding:0}
#extra .ma-dashboard .ma-personal-config .opts .subhead{display:none}
#extra .ma-dashboard .ma-personal-config .opts>select{grid-column:1;grid-row:1;width:100%;max-width:none;min-width:0;height:42px;margin:0;padding:0 12px;border:1px solid var(--aurea-border);border-radius:11px;background:var(--aurea-glass);color:var(--aurea-text);font:500 12px var(--aurea-font)}
#extra .ma-dashboard .ma-personal-config .opts>.controls{grid-column:2;grid-row:1;display:flex;flex-wrap:wrap;gap:8px;margin:0}
#extra .ma-dashboard .ma-personal-config .opts>.controls button{min-height:40px;margin:0;padding:8px 12px;border:1px solid var(--aurea-border);border-radius:11px;background:var(--aurea-glass);color:var(--aurea-text);font:650 11px/1.3 var(--aurea-font)}
#extra .ma-dashboard .ma-dashboard-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px;min-width:0}
#extra .ma-dashboard .ma-dashboard-grid>section.ma-panel,#extra .ma-dashboard>section.ma-panel{display:block;min-width:0;overflow:hidden;margin:0;padding:19px;border:1px solid var(--aurea-border);border-radius:19px;background:var(--aurea-surface)}
#extra .ma-dashboard .ma-panel-heading{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin:0 0 15px;padding:0}
#extra .ma-dashboard .ma-panel-heading>b{display:grid;place-items:center;flex:0 0 auto;min-width:28px;height:28px;padding:0 8px;border:1px solid color-mix(in srgb,var(--aurea-accent) 26%,var(--aurea-border));border-radius:999px;background:color-mix(in srgb,var(--aurea-accent) 9%,var(--aurea-surface));color:var(--aurea-accent);font:700 11px/1 var(--aurea-font)}
#extra .ma-dashboard .ma-chip-groups{display:grid;gap:14px}
#extra .ma-dashboard .ma-chip-groups label{display:block;width:auto;margin:0 0 8px;padding:0;border:0;background:transparent;color:var(--aurea-muted);font:800 9px/1.3 var(--aurea-font);letter-spacing:.13em}
#extra .ma-dashboard .ma-chip-list{display:flex;flex-wrap:wrap;gap:7px;min-width:0}
#extra .ma-dashboard .ma-chip{display:inline-flex;align-items:center;max-width:100%;overflow:hidden;border:1px solid var(--aurea-border);border-radius:12px;background:var(--aurea-glass)}
#extra .ma-dashboard .ma-chip-main{display:flex;align-items:center;gap:8px;min-width:0;margin:0;padding:7px 10px;border:0;background:transparent;color:var(--aurea-text);font-size:11px;font-weight:650}
#extra .ma-dashboard .ma-chip-remove{width:30px;min-width:30px;height:34px;margin:0;padding:0;border:0;border-left:1px solid var(--aurea-border);border-radius:0;background:transparent;color:var(--aurea-muted)}
#extra .ma-dashboard .ma-team-chip,#extra .ma-dashboard .ma-title-chip{display:inline-flex;align-items:center;gap:7px;min-height:37px;margin:0;padding:6px 10px;border:1px solid var(--aurea-border);border-radius:11px;background:var(--aurea-glass);color:var(--aurea-text);font-size:11px}
#extra .ma-dashboard .ma-team-chip b{display:inline-block;color:var(--aurea-muted);font-size:13px}
#extra .ma-dashboard .ma-alert-list{display:grid;gap:7px}
#extra .ma-dashboard .ma-alert-row{display:flex;align-items:center;gap:10px;width:100%;margin:0;padding:10px;border:1px solid var(--aurea-border);border-radius:12px;background:var(--aurea-glass);color:var(--aurea-text);text-align:left}
#extra .ma-dashboard .ma-alert-row>span:nth-child(2){display:grid;gap:3px;min-width:0}
#extra .ma-dashboard .ma-alert-row b{display:block;color:var(--aurea-text);font:700 11px/1.35 var(--aurea-font)}
#extra .ma-dashboard .ma-alert-row small{display:block;color:var(--aurea-muted);font-size:10px}
#extra .ma-dashboard .ma-alert-row i{margin-left:auto;color:var(--aurea-muted);font-size:9px;font-style:normal;white-space:nowrap}
#extra .ma-dashboard .ma-empty{display:grid;justify-items:start;gap:6px;margin:0;padding:18px;border:1px dashed var(--aurea-border);border-radius:13px;background:var(--aurea-glass)}
#extra .ma-dashboard .ma-empty>b{font:700 12px/1.35 var(--aurea-font);color:var(--aurea-text)}
#extra .ma-dashboard .ma-empty>small{color:var(--aurea-muted);font-size:10px;line-height:1.55}
#extra .ma-dashboard .ma-text-link{margin:0;padding:7px 0;border:0;background:transparent;color:var(--aurea-accent);font-size:11px;font-weight:700}
#extra .ma-dashboard .ma-footer-note{margin:0;padding:10px 3px;color:var(--aurea-muted);font-size:10px;line-height:1.6;text-align:center}
.aurea-skeleton-stage{display:grid;gap:14px;width:100%;max-width:1120px;margin:8px auto 30px;padding:0}
.aurea-skeleton-stage .aurea-skeleton-hero{display:flex;align-items:center;justify-content:space-between;min-height:150px;padding:24px;border:1px solid var(--aurea-border);border-radius:19px;background:var(--aurea-surface)}
.aurea-skeleton-stage .aurea-skeleton-hero>div{display:grid;gap:12px;width:min(60%,420px)}
.aurea-skeleton-stage .aurea-skeleton-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.aurea-skeleton-stage .aurea-skeleton-grid>i{display:block;height:150px;border-radius:16px}
body.dark #extra .ma-dashboard .ma-panel,body.dark #extra .ma-dashboard .ma-profile-tools,body.dark #extra .ma-dashboard .ma-metric,body.dark #extra .ma-dashboard .ma-personal-config{border-color:rgba(226,190,121,.14);background:rgba(18,27,36,.94)}
@media(max-width:790px){
 #extra .ma-dashboard{gap:12px;margin:4px auto 24px}
 #extra .ma-dashboard>section.ma-welcome{min-height:180px;padding:20px;border-radius:18px}
 #extra .ma-dashboard .ma-welcome-art{flex-basis:100px;width:100px;height:115px;opacity:.8}
 #extra .ma-dashboard .ma-welcome h2{font-size:32px}
 #extra .ma-dashboard .ma-metrics{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
 #extra .ma-dashboard .ma-metric{padding:12px}
 #extra .ma-dashboard>section.ma-profile-tools{display:grid;padding:15px}
 #extra .ma-dashboard .ma-action-row{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
 #extra .ma-dashboard .ma-action-row button{width:100%;min-width:0}
 #extra .ma-dashboard>section.ma-personal-config{padding:13px}
 #extra .ma-dashboard .ma-personal-config .opts{grid-template-columns:minmax(0,1fr);gap:9px}
 #extra .ma-dashboard .ma-personal-config .opts>select{grid-column:1;grid-row:auto}
 #extra .ma-dashboard .ma-personal-config .opts>.controls{grid-column:1;grid-row:auto;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
 #extra .ma-dashboard .ma-personal-config .opts>.controls button{width:100%;min-width:0;padding:8px 7px}
 #extra .ma-dashboard .ma-dashboard-grid{grid-template-columns:minmax(0,1fr);gap:11px}
 #extra .ma-dashboard .ma-dashboard-grid>section.ma-panel,#extra .ma-dashboard>section.ma-panel{padding:14px;border-radius:15px}
 .aurea-skeleton-stage .aurea-skeleton-grid{grid-template-columns:minmax(0,1fr)}
}
@media(max-width:390px){#extra .ma-dashboard .ma-welcome-art{display:none}#extra .ma-dashboard .ma-metric>b{font-size:20px}}
"""

SKELETON_HELPER = r'''function aureaLoadingSkeleton(){
 const pulse='<i class="aurea-skeleton-line"></i>';
 const card='<article class="aurea-skeleton-card" aria-hidden="true"><div class="aurea-skeleton-cover"></div><section>'+pulse+pulse+'<i class="aurea-skeleton-title"></i>'+pulse+'</section></article>';
 const cards=n=>Array.from({length:n},()=>card).join('');
 const clean=()=>[$('cards'),$('extra'),$('football')].filter(Boolean).forEach(el=>el.removeAttribute('aria-busy'));
 clean();
 if(page===0){$('cards').innerHTML=cards(6);$('cards').classList.remove('single');$('cards').setAttribute('aria-busy','true');return}
 if(page===1){$('football').innerHTML='<div class="aurea-skeleton-stage" aria-hidden="true"><div class="aurea-skeleton-hero"><div>'+pulse+'<i class="aurea-skeleton-title"></i>'+pulse+pulse+'</div><i class="ma-skeleton-orb"></i></div><div class="aurea-skeleton-grid">'+Array.from({length:4},()=>'<i class="aurea-skeleton-title" style="height:150px;width:100%"></i>').join('')+'</div></div>';$('football').setAttribute('aria-busy','true');return}
 if(page===3){$('extra').innerHTML='<div class="ma-skeleton-dashboard" aria-hidden="true"><div class="ma-skeleton-hero"><div>'+pulse+'<i class="aurea-skeleton-title"></i>'+pulse+pulse+'</div><i class="ma-skeleton-orb"></i></div><div class="ma-skeleton-metrics">'+Array.from({length:4},()=>'<i></i>').join('')+'</div><div class="ma-skeleton-grid"><i></i><i></i><i></i><i></i></div></div>';$('extra').setAttribute('aria-busy','true');return}
 $('extra').innerHTML='<div class="aurea-skeleton-stage" aria-hidden="true"><div class="aurea-skeleton-hero"><div>'+pulse+'<i class="aurea-skeleton-title"></i>'+pulse+'</div></div><div class="aurea-skeleton-grid">'+cards(4)+'</div></div>';$('extra').setAttribute('aria-busy','true');
}'''

def replace_js_function(source: str, signature: str, replacement: str) -> str:
    start = source.find(signature)
    if start < 0 or source.find(signature, start + 1) >= 0:
        raise ValueError(f"No se reconoce {signature}")
    brace = source.find("{", start + len(signature))
    depth = 1
    quote = None
    escaped = False
    i = brace + 1
    while i < len(source):
        ch = source[i]
        if quote:
            if escaped: escaped = False
            elif ch == "\\\\": escaped = True
            elif ch == quote: quote = None
        elif ch in ("'", '"', "`"): quote = ch
        elif ch == "{": depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return source[:start] + replacement + source[i+1:]
        i += 1
    raise ValueError(f"Llaves sin cerrar: {signature}")

def patch_repair(package: Path) -> None:
    web = package.resolve() / "dist"
    plus_path, index_path, sw_path = web/"plus.js", web/"index.html", web/"sw.js"
    js = plus_path.read_text(encoding="utf-8")
    old = "if(!data.updated){if(page!==1)aureaLoadingSkeleton();else $('extra').innerHTML=empty($('status').textContent||'Cargando programación…');return}$('cards')?.removeAttribute('aria-busy');$('extra')?.removeAttribute('aria-busy');"
    new = "if(!data.updated){aureaLoadingSkeleton();return}$('cards')?.removeAttribute('aria-busy');$('extra')?.removeAttribute('aria-busy');$('football')?.removeAttribute('aria-busy');"
    if old in js: js = js.replace(old, new, 1)
    elif new not in js: raise ValueError("No se reconoce el estado de carga de redraw()")
    plus_path.write_text(js, encoding="utf-8")
    html = index_path.read_text(encoding="utf-8")
    html = replace_js_function(html, "function aureaLoadingSkeleton()", SKELETON_HELPER)
    old_guards = (
        "if(!data)return;if(page){redraw();return}info();",
        "if(!data)return;if(!data.updated){if(page)redraw();else aureaLoadingSkeleton();return}if($('cards'))$('cards').removeAttribute('aria-busy');if($('extra'))$('extra').removeAttribute('aria-busy');if(page){redraw();return}info();",
        "if(!data)return;if(!data.updated){aureaLoadingSkeleton();return}if($('cards'))$('cards').removeAttribute('aria-busy');if($('extra'))$('extra').removeAttribute('aria-busy');if(page){redraw();return}info();",
    )
    new_guard = "if(!data)return;if(!data.updated){aureaLoadingSkeleton();return}if($('cards'))$('cards').removeAttribute('aria-busy');if($('extra'))$('extra').removeAttribute('aria-busy');if($('football'))$('football').removeAttribute('aria-busy');if(page){redraw();return}info();"
    for old_guard in old_guards:
        if old_guard in html:
            html = html.replace(old_guard, new_guard, 1)
            break
    else:
        if new_guard not in html:
            raise ValueError("No se reconoce el control inicial de carga de la guía")
    style = web/"mi-aurea.css"
    css = style.read_text(encoding="utf-8")
    if "#extra .ma-dashboard section" not in css:
        style.write_text(css + "\n" + CSS_FIX, encoding="utf-8")
    link = '<link rel="stylesheet" href="./mi-aurea.css?v=2">'
    html, count = re.subn(r'<link rel="stylesheet" href="\./mi-aurea\.css(?:\?v=\d+)?">', link, html, count=1)
    if count != 1: raise ValueError("No se pudo actualizar la versión de mi-aurea.css")
    index_path.write_text(html, encoding="utf-8")
    # Keep the fixed desktop sidebar from being widened by generic #pages styles.
    layout_path = web/"design-system.css"
    layout_css = layout_path.read_text(encoding="utf-8")
    sidebar_fix = r"""
/* Desktop sidebar geometry: isolate the fixed rail from generic navigation styles. */
@media(min-width:1050px){
  body:not(.focus4) #pages{
    position:fixed!important;inset:0 auto 0 0!important;
    width:var(--side)!important;min-width:var(--side)!important;max-width:var(--side)!important;
    height:100dvh!important;margin:0!important;padding:98px 13px 20px!important;
    display:flex!important;flex-direction:column!important;align-items:stretch!important;
    justify-content:flex-start!important;gap:8px!important;
    overflow-x:hidden!important;overflow-y:auto!important;
  }
  body:not(.focus4) #pages button{
    display:flex!important;flex:0 0 48px!important;
    width:100%!important;min-width:0!important;max-width:100%!important;
    min-height:48px!important;align-items:center!important;justify-content:flex-start!important;
    padding:13px 14px!important;
  }
  body.fold4 #pages{width:82px!important;min-width:82px!important;max-width:82px!important}
  body.fold4 #pages button{justify-content:center!important}
}
@media(max-width:790px){
  body:not(.focus4) #pages{
    position:fixed!important;top:auto!important;right:10px!important;bottom:calc(10px + env(safe-area-inset-bottom))!important;left:10px!important;
    width:auto!important;max-width:540px!important;height:auto!important;min-height:54px!important;max-height:none!important;
    margin-inline:auto!important;padding:3px 4px!important;display:grid!important;
    grid-template-columns:repeat(5,minmax(0,1fr))!important;align-items:stretch!important;justify-content:stretch!important;
    gap:0!important;overflow:visible!important;
  }
  body:not(.focus4) #pages button{
    display:flex!important;flex:0 0 auto!important;flex-direction:column!important;
    width:100%!important;min-width:0!important;max-width:100%!important;min-height:54px!important;
    align-items:center!important;justify-content:center!important;gap:5px!important;padding:9px 2px!important;
    overflow:hidden!important;
  }
  body:not(.focus4) #pages button span{display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;font-size:11px}
  body:not(.focus4) #pages button svg{width:18px;height:18px}
}
"""
    if "/* Desktop sidebar geometry: isolate the fixed rail" not in layout_css:
        layout_css += "\n" + sidebar_fix
    surface_fix = r"""
/* Seamless scrolling canvas: use the same gradient as the page backdrop. */
body.dark main,
body.dark #tv,
body.dark #football,
body.dark #extra{
  background:transparent!important;
  background-color:transparent!important;
}
/* Editorial section headings are text, not cards: keep the page backdrop visible. */
body.dark .subhead,
body.dark #extra .shelf4>.subhead{
  background:transparent!important;
  background-color:transparent!important;
  border-color:transparent!important;
  box-shadow:none!important;
}
"""
    if "/* Seamless scrolling canvas: use the same gradient as the page backdrop. */" not in layout_css:
        layout_css += "\n" + surface_fix
    elif "/* Editorial section headings are text, not cards: keep the page backdrop visible. */" not in layout_css:
        layout_css += "\n" + surface_fix
    layout_path.write_text(layout_css, encoding="utf-8")
    sw = sw_path.read_text(encoding="utf-8")
    cache = re.search(r"const CACHE='aurea-shell-v(\d+)'", sw)
    if not cache: raise ValueError("No se reconoce la caché del service worker")
    if int(cache.group(1)) < 33:
        sw = sw[:cache.start()] + "const CACHE='aurea-shell-v33'" + sw[cache.end():]
        sw_path.write_text(sw, encoding="utf-8")
    print("Reparación Mi Áurea aplicada: CSS aislado, skeletons por página y caché v33", flush=True)

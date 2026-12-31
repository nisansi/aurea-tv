#!/usr/bin/env python3
"""Apply Áurea TV's shared visual foundation to the packaged web app."""
from __future__ import annotations

import argparse
from pathlib import Path

CSS = r"""/* Áurea TV — Design System 1.0 */
:root{
  --aurea-font:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
  --aurea-display:Georgia,"Times New Roman",serif;
  --aurea-radius-xs:8px;--aurea-radius-sm:12px;--aurea-radius-md:16px;--aurea-radius-lg:22px;
  --aurea-shadow-card:0 8px 28px rgba(34,27,13,.055);
  --aurea-shadow-float:0 18px 56px rgba(0,0,0,.18);
  --aurea-focus:0 0 0 3px color-mix(in srgb,var(--shine) 42%,transparent);
  --aurea-motion:180ms cubic-bezier(.2,.7,.2,1);
}
body{font-family:var(--aurea-font);letter-spacing:-.012em;line-height:1.5;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;accent-color:var(--gold)}
body.dark{color-scheme:dark;--aurea-shadow-card:0 10px 32px rgba(0,0,0,.2)}
body,button,input,select,textarea{font-family:var(--aurea-font)}
h1,h2,h3,.brand,.tile strong,#deck6 h3{font-family:var(--aurea-display)}
h1,h2,h3{line-height:1.12;text-wrap:balance}
header{background:color-mix(in srgb,var(--card) 92%,transparent);backdrop-filter:saturate(140%) blur(16px)}
article,.scroll,.box5,.r5,#studio5>div{box-shadow:var(--aurea-shadow-card)}
article,.scroll,.box5,.r5{border-radius:var(--aurea-radius-md)}
button,select,label,.tile,.logos6 button,#panel{transition:background-color var(--aurea-motion),border-color var(--aurea-motion),color var(--aurea-motion),box-shadow var(--aurea-motion),transform var(--aurea-motion)}
button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible,[tabindex]:focus-visible{outline:2px solid var(--shine);outline-offset:3px;box-shadow:var(--aurea-focus)}
button:disabled{opacity:.48;cursor:not-allowed}
::selection{background:color-mix(in srgb,var(--shine) 35%,transparent);color:var(--ink)}
#pages{border-radius:0 0 var(--aurea-radius-sm) var(--aurea-radius-sm)}
#pages button{border-radius:var(--aurea-radius-sm);min-height:42px;padding-inline:12px}
#pages button[aria-current="page"],#pages button.on{background:var(--wash);color:var(--gold)}
.controls button,.pill,.star,.network button,.controls select{border-radius:999px}
.controls button:hover,.pill:hover,.network button:hover,.logos6 button:hover{border-color:var(--shine)}
#panel{box-shadow:var(--aurea-shadow-float)}
#panel button.close{border-radius:999px}
input::placeholder,textarea::placeholder{color:var(--soft);opacity:.72}
:where(.tile,article,.logos6 button,.r5){-webkit-tap-highlight-color:transparent}
@media(hover:hover) and (prefers-reduced-motion:no-preference){article:hover{border-color:color-mix(in srgb,var(--shine) 42%,var(--line))}.tile:hover{box-shadow:0 12px 30px rgba(0,0,0,.12)}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}}
@media(max-width:790px){body{letter-spacing:0}#pages button{min-height:44px;padding-inline:8px}article{border-radius:var(--aurea-radius-sm)}}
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
    css_path.write_text(CSS, encoding="utf-8")
    html = index.read_text(encoding="utf-8")
    marker = '<link rel="stylesheet" href="./design-system.css?v=1">'
    if marker not in html:
        anchor = '<link rel="stylesheet" href="./elite.css">'
        if html.count(anchor) != 1:
            raise ValueError("No se reconoce el punto de inserción de estilos de Áurea")
        html = html.replace(anchor, anchor + marker, 1)
        index.write_text(html, encoding="utf-8")
    print("Design System 1.0 aplicado: tokens, tipografía, superficies, foco y movimiento reducido.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

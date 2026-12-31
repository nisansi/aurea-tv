#!/usr/bin/env python3
"""Apply Áurea TV's shared visual foundation to the packaged web app."""
from __future__ import annotations

import argparse
from pathlib import Path

CSS = r"""/* Áurea TV — Design System 1.9 · cinematic player surface */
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


/* Áurea TV — EPG editorial layout and programme cards */
#tv .intro{
  display:flex;
  align-items:flex-end;
  justify-content:space-between;
  gap:clamp(16px,3vw,34px);
  margin:0 auto 20px;
  padding:clamp(18px,2.4vw,30px) 0 8px;
}
#tv .intro h1{
  margin:0;
  font-size:clamp(34px,4.2vw,50px);
  letter-spacing:-.045em;
  line-height:1.04;
}
#tv .intro p{
  max-width:64ch;
  margin:.6em 0 0;
  color:var(--aurea-muted);
  font-size:14px;
  line-height:1.65;
}
#tv .bar{
  display:flex;
  align-items:center;
  flex-wrap:wrap;
  gap:12px;
  margin:16px 0 18px;
  padding:14px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 84%,transparent);
  border-radius:20px;
  background:var(--aurea-glass);
  backdrop-filter:blur(16px) saturate(130%);
  box-shadow:0 10px 28px rgba(0,0,0,.045);
}
#tv .controls{
  display:flex;
  align-items:center;
  flex-wrap:wrap;
  gap:8px;
  padding:7px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 78%,transparent);
  border-radius:15px;
  background:color-mix(in srgb,var(--aurea-surface) 86%,transparent);
}
#tv .controls input,#tv .controls select,#tv .controls button{
  min-height:42px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 86%,transparent);
  border-radius:11px;
  background:var(--aurea-surface);
  color:var(--aurea-text);
  font-size:13px;
}
#tv .controls input{min-width:min(220px,100%);padding:9px 12px}
#tv .controls select,#tv .controls button{padding:8px 12px}
#tv .controls button.on{
  border-color:color-mix(in srgb,var(--aurea-accent) 48%,var(--aurea-border));
  background:color-mix(in srgb,var(--aurea-accent) 12%,var(--aurea-surface));
  color:var(--aurea-accent);
}
#tv .subhead{
  display:flex;
  align-items:center;
  justify-content:space-between;
  flex-wrap:wrap;
  gap:10px 18px;
  margin:18px 0 12px;
}
#tv .subhead h2,#tv .subhead h3{
  margin:0;
  font-size:clamp(19px,2vw,25px);
  letter-spacing:-.025em;
}
#cats,#subs,#leagues{
  display:flex;
  align-items:center;
  flex-wrap:wrap;
  gap:8px;
}
#cats button,#subs button,#leagues button{
  min-height:39px;
  padding:8px 13px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 88%,transparent);
  border-radius:999px;
  background:color-mix(in srgb,var(--aurea-surface) 90%,transparent);
  color:var(--aurea-muted);
  font-size:12px;
  font-weight:650;
  letter-spacing:.01em;
}
#cats button.on,#subs button.on,#leagues button.on{
  border-color:color-mix(in srgb,var(--aurea-accent) 44%,var(--aurea-border));
  background:color-mix(in srgb,var(--aurea-accent) 13%,var(--aurea-surface));
  color:var(--aurea-accent);
  box-shadow:0 4px 14px var(--aurea-glow);
}
#cards{
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));
  align-items:stretch;
  gap:clamp(13px,1.5vw,20px);
  margin-top:14px;
}
#cards article{
  display:flex;
  flex-direction:column;
  min-width:0;
  min-height:260px;
  padding:0;
  border:1px solid color-mix(in srgb,var(--aurea-border) 88%,transparent);
  border-radius:20px;
  background:color-mix(in srgb,var(--aurea-surface) 96%,transparent);
  box-shadow:0 9px 28px rgba(0,0,0,.045);
  overflow:hidden;
}
#cards article h2,#cards article h3{
  letter-spacing:-.025em;
  line-height:1.18;
}
#cards article h3{
  margin:0;
  font-family:var(--aurea-font);
  font-size:16px;
  font-weight:750;
}
#cards article .row{
  display:flex;
  align-items:center;
  justify-content:space-between;
  flex-wrap:wrap;
  gap:7px 12px;
}
#cards article .date{
  display:inline-flex;
  align-items:center;
  gap:6px;
  width:max-content;
  max-width:100%;
  padding:5px 9px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 75%,transparent);
  border-radius:999px;
  background:color-mix(in srgb,var(--aurea-surface) 88%,transparent);
  color:var(--aurea-muted);
  font-size:11px;
  font-weight:700;
  letter-spacing:.025em;
}
#cards article section{
  padding:12px 15px;
}
#cards article section+section{
  border-top:1px solid color-mix(in srgb,var(--aurea-border) 72%,transparent);
}
#cards article .item{
  position:relative;
  margin:7px 10px;
  padding:12px 13px;
  border:1px solid transparent;
  border-radius:13px;
  background:color-mix(in srgb,var(--aurea-surface) 88%,transparent);
  transition:background-color var(--aurea-motion),border-color var(--aurea-motion),transform var(--aurea-motion);
}
#cards article .item:first-child{margin-top:10px}
#cards article .item:last-child{margin-bottom:10px}
#cards article .item .row{gap:6px 10px}
#cards article .item time,#cards article time{
  color:var(--aurea-muted);
  font-size:11px;
  font-variant-numeric:tabular-nums;
}
#cards article .item strong,#cards article .item b{
  color:var(--aurea-text);
  font-size:13px;
  font-weight:700;
}
#cards article .item small{
  display:block;
  color:var(--aurea-muted);
  font-size:11px;
  line-height:1.5;
}
#cards article .item.active,#cards article .item.on{
  border-color:color-mix(in srgb,var(--aurea-accent) 34%,var(--aurea-border));
  background:linear-gradient(110deg,color-mix(in srgb,var(--aurea-accent) 10%,var(--aurea-surface)),var(--aurea-surface));
  box-shadow:inset 3px 0 0 var(--aurea-accent);
}
#cards article .watch{
  border:1px solid color-mix(in srgb,var(--aurea-border) 74%,transparent);
  border-radius:14px;
  background:color-mix(in srgb,var(--aurea-surface) 90%,transparent);
}
#cards article img{
  max-width:100%;
  object-fit:contain;
}
#cards article progress,#cards article .progress,[role=progressbar]{
  width:100%;
  max-width:100%;
  height:5px;
  border:0;
  border-radius:999px;
  accent-color:var(--aurea-accent);
  overflow:hidden;
}
#cards article progress::-webkit-progress-bar{border-radius:999px;background:color-mix(in srgb,var(--aurea-border) 58%,transparent)}
#cards article progress::-webkit-progress-value{border-radius:999px;background:var(--aurea-accent)}
#cards article progress::-moz-progress-bar{border-radius:999px;background:var(--aurea-accent)}
#tv .timeRow{
  display:flex;
  align-items:center;
  gap:8px;
  max-width:100%;
  margin:12px 0;
  padding:8px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 82%,transparent);
  border-radius:16px;
  background:var(--aurea-glass);
  overflow-x:auto;
  overscroll-behavior-x:contain;
  scrollbar-width:thin;
}
#tv .timeRow>button{
  flex:0 0 auto;
  min-height:40px;
  padding:8px 13px;
  border:1px solid transparent;
  border-radius:11px;
  background:transparent;
  color:var(--aurea-muted);
  font-size:12px;
  font-weight:650;
  white-space:nowrap;
}
#tv .timeRow>button.on,#tv .timeRow>button[aria-pressed=true]{
  border-color:color-mix(in srgb,var(--aurea-accent) 38%,var(--aurea-border));
  background:color-mix(in srgb,var(--aurea-accent) 12%,var(--aurea-surface));
  color:var(--aurea-accent);
}
#tv .axis{
  display:flex;
  align-items:center;
  gap:6px;
  max-width:100%;
  padding:7px 0;
  overflow-x:auto;
  overscroll-behavior-x:contain;
  scrollbar-width:thin;
}
#tv .axis button{
  flex:0 0 auto;
  min-width:54px;
  min-height:38px;
  padding:7px 10px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 76%,transparent);
  border-radius:10px;
  background:color-mix(in srgb,var(--aurea-surface) 88%,transparent);
  color:var(--aurea-muted);
  font-size:11px;
  font-variant-numeric:tabular-nums;
}
#tv .axis button.on{
  border-color:color-mix(in srgb,var(--aurea-accent) 42%,var(--aurea-border));
  background:color-mix(in srgb,var(--aurea-accent) 11%,var(--aurea-surface));
  color:var(--aurea-accent);
}
#tv #load{
  min-height:44px;
  padding:10px 16px;
  border:1px solid color-mix(in srgb,var(--aurea-accent) 38%,var(--aurea-border));
  border-radius:13px;
  background:color-mix(in srgb,var(--aurea-accent) 11%,var(--aurea-surface));
  color:var(--aurea-accent);
  font-weight:700;
}
#sources{
  margin-top:28px;
  padding:15px 17px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 78%,transparent);
  border-radius:16px;
  background:color-mix(in srgb,var(--aurea-surface) 86%,transparent);
  color:var(--aurea-muted);
  font-size:11px;
  line-height:1.8;
}
#sources a{
  color:var(--aurea-muted);
  text-decoration-color:color-mix(in srgb,var(--aurea-accent) 55%,transparent);
  text-underline-offset:3px;
}
#sources a:hover{color:var(--aurea-accent)}
#epg-status{font-weight:700;color:var(--aurea-accent)}
#epg-coverage summary,#epg-source-health summary{
  color:var(--aurea-text);
  font-weight:700;
  cursor:pointer;
}
body.dark #tv .bar,body.dark #tv .controls,body.dark #tv .timeRow,body.dark #tv .axis,
body.dark #cards article,body.dark #cards article .item,body.dark #sources{
  border-color:rgba(222,195,147,.14);
}
body.dark #tv .bar,body.dark #tv .timeRow{background:rgba(17,26,34,.86)}
body.dark #tv .controls,body.dark #tv .controls input,body.dark #tv .controls select,
body.dark #tv .controls button,body.dark #tv .axis button,body.dark #cards article .item{
  background:rgba(24,34,43,.86);
  color:#e9e5d9;
}
body.dark #tv .controls button.on,body.dark #cats button.on,body.dark #subs button.on,body.dark #leagues button.on,
body.dark #tv .timeRow>button.on,body.dark #tv .timeRow>button[aria-pressed=true],body.dark #tv .axis button.on{
  background:rgba(215,176,107,.15);
  border-color:rgba(226,190,121,.32);
  color:#f0d39a;
}
body.dark #cards article .item.active,body.dark #cards article .item.on{
  background:linear-gradient(110deg,rgba(215,176,107,.13),rgba(24,34,43,.9));
  box-shadow:inset 3px 0 0 #e6c27e;
}
body.dark #cards article .item strong,body.dark #cards article .item b{color:#f5f0e5}
@media(hover:hover) and (prefers-reduced-motion:no-preference){
  #cards article .item:hover{
    border-color:color-mix(in srgb,var(--aurea-accent) 24%,var(--aurea-border));
    background:color-mix(in srgb,var(--aurea-accent) 6%,var(--aurea-surface));
    transform:translateY(-1px);
  }
  #tv .timeRow>button:hover,#tv .axis button:hover{
    border-color:color-mix(in srgb,var(--aurea-accent) 34%,var(--aurea-border));
    color:var(--aurea-accent);
  }
}
@media(max-width:790px){
  #tv .intro{display:block;margin-bottom:12px;padding-top:16px}
  #tv .intro h1{font-size:clamp(31px,8vw,40px)}
  #tv .intro p{font-size:13px}
  #tv .bar{gap:9px;padding:10px;border-radius:16px}
  #tv .controls{width:100%;padding:6px}
  #tv .controls input{flex:1 1 180px;min-width:0}
  #tv .controls select{flex:1 1 120px;min-width:0}
  #cats,#subs,#leagues{gap:6px}
  #cats button,#subs button,#leagues button{min-height:38px;padding:7px 11px}
  #cards{grid-template-columns:1fr;gap:12px}
  #cards article{min-height:0;border-radius:17px}
  #cards article section{padding:10px 12px}
  #cards article .item{margin:6px 8px;padding:11px}
  #tv .timeRow{margin-inline:0;padding:6px}
  #tv .axis{padding-block:5px}
  #sources{margin-top:20px;padding:12px}
}
@media(min-width:791px) and (max-width:1024px){
  #cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
}


/* Áurea TV — cinematic player surface */
#panel{
  border:1px solid color-mix(in srgb,var(--aurea-accent) 18%,var(--aurea-border));
  border-radius:24px;
  background:linear-gradient(145deg,color-mix(in srgb,var(--aurea-surface) 96%,transparent),color-mix(in srgb,var(--aurea-night-soft) 8%,var(--aurea-surface)));
  box-shadow:0 24px 72px rgba(0,0,0,.24),0 0 0 1px color-mix(in srgb,var(--aurea-accent) 6%,transparent);
  backdrop-filter:blur(24px) saturate(145%);
}
#panel video,dialog video,video{
  display:block;
  width:100%;
  max-width:100%;
  height:auto;
  max-height:76vh;
  aspect-ratio:16/9;
  border:1px solid rgba(255,255,255,.09);
  border-radius:18px;
  background:#05080c;
  object-fit:contain;
  box-shadow:0 16px 42px rgba(0,0,0,.28),inset 0 0 0 1px rgba(255,255,255,.025);
  color-scheme:dark;
}
#panel iframe,dialog iframe{
  display:block;
  width:100%;
  max-width:100%;
  min-height:180px;
  aspect-ratio:16/9;
  border:1px solid rgba(255,255,255,.09);
  border-radius:18px;
  background:#05080c;
  box-shadow:0 16px 42px rgba(0,0,0,.24);
}
#panel button.close{
  display:inline-grid;
  place-items:center;
  width:40px;
  min-width:40px;
  height:40px;
  min-height:40px;
  padding:0;
  border:1px solid color-mix(in srgb,var(--aurea-border) 82%,transparent);
  border-radius:999px;
  background:color-mix(in srgb,var(--aurea-surface) 92%,transparent);
  color:var(--aurea-text);
  box-shadow:0 5px 16px rgba(0,0,0,.1);
}
#panel button.close:hover{
  border-color:color-mix(in srgb,var(--aurea-danger) 48%,var(--aurea-border));
  background:color-mix(in srgb,var(--aurea-danger) 10%,var(--aurea-surface));
  color:var(--aurea-danger);
}
#panel .player-controls,#panel .controls,dialog .player-controls{
  display:flex;
  align-items:center;
  flex-wrap:wrap;
  gap:8px;
  padding:9px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 80%,transparent);
  border-radius:15px;
  background:color-mix(in srgb,var(--aurea-surface) 78%,transparent);
}
#panel .player-controls button,#panel .controls button,dialog .player-controls button{
  min-width:40px;
  min-height:40px;
  border:1px solid color-mix(in srgb,var(--aurea-border) 84%,transparent);
  border-radius:11px;
  background:color-mix(in srgb,var(--aurea-surface) 92%,transparent);
  color:var(--aurea-text);
}
#panel .player-controls button:hover,#panel .controls button:hover,dialog .player-controls button:hover{
  border-color:color-mix(in srgb,var(--aurea-accent) 45%,var(--aurea-border));
  color:var(--aurea-accent);
}
#panel input[type=range],dialog input[type=range]{
  accent-color:var(--aurea-accent);
}
#panel h2,#panel h3,dialog h2,dialog h3{
  margin-block:8px;
  color:var(--aurea-text);
  letter-spacing:-.025em;
}
#panel small,dialog small{color:var(--aurea-muted)}
video:fullscreen{
  width:100vw;
  height:100vh;
  max-height:100vh;
  aspect-ratio:auto;
  border:0;
  border-radius:0;
  box-shadow:none;
  background:#000;
}
video:-webkit-full-screen{
  width:100vw;
  height:100vh;
  max-height:100vh;
  border:0;
  border-radius:0;
  box-shadow:none;
  background:#000;
}
#panel:fullscreen,dialog:fullscreen{
  width:100vw;
  height:100vh;
  max-width:none;
  max-height:none;
  border:0;
  border-radius:0;
  background:#05080c;
  box-shadow:none;
}
#panel:fullscreen video,dialog:fullscreen video{
  width:100%;
  height:100%;
  max-height:100%;
  border:0;
  border-radius:0;
  box-shadow:none;
}
body.dark #panel{
  border-color:rgba(226,190,121,.18);
  background:linear-gradient(145deg,rgba(18,27,36,.97),rgba(8,13,19,.98));
  box-shadow:0 28px 80px rgba(0,0,0,.48),0 0 0 1px rgba(226,190,121,.055);
}
body.dark #panel button.close{
  border-color:rgba(226,190,121,.15);
  background:rgba(29,39,47,.94);
  color:#eee9dc;
}
body.dark #panel .player-controls,body.dark #panel .controls,body.dark dialog .player-controls{
  border-color:rgba(226,190,121,.14);
  background:rgba(12,19,26,.86);
}
body.dark #panel .player-controls button,body.dark #panel .controls button,body.dark dialog .player-controls button{
  border-color:rgba(226,190,121,.14);
  background:rgba(27,37,46,.94);
  color:#eee9dc;
}
@media(hover:hover) and (prefers-reduced-motion:no-preference){
  #panel button.close,#panel .player-controls button,#panel .controls button{
    transition:background-color var(--aurea-motion),border-color var(--aurea-motion),color var(--aurea-motion),transform var(--aurea-motion);
  }
  #panel button.close:active,#panel .player-controls button:active,#panel .controls button:active{
    transform:scale(.96);
  }
}
@media(max-width:790px){
  #panel{
    max-width:calc(100vw - 20px);
    padding:12px;
    border-radius:19px;
  }
  #panel video,dialog video,video{
    max-height:62vh;
    border-radius:13px;
  }
  #panel iframe,dialog iframe{
    min-height:160px;
    border-radius:13px;
  }
  #panel .player-controls,#panel .controls,dialog .player-controls{
    gap:6px;
    padding:7px;
  }
}
@media(prefers-reduced-motion:reduce){
  #panel video,dialog video,video{
    scroll-behavior:auto;
  }
}


/* Áurea TV — Premium visual refresh · selected aesthetic batch */
:root{
  --aurea-glass-strong:rgba(17,27,37,.78);
  --aurea-glass-soft:rgba(20,31,42,.48);
  --aurea-gold-halo:0 0 34px rgba(226,190,121,.10);
  --aurea-card-depth:0 18px 48px rgba(0,0,0,.22);
  --aurea-radius-xl:28px;
}
body.dark{
  --aurea-glass-strong:rgba(16,26,36,.82);
  --aurea-glass-soft:rgba(20,32,44,.54);
  --aurea-gold-halo:0 0 38px rgba(226,190,121,.12);
}
body{isolation:isolate}
body::before{
  content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;
  background:
    radial-gradient(ellipse at 18% 8%,rgba(226,190,121,.045),transparent 34rem),
    radial-gradient(ellipse at 82% 72%,rgba(80,137,168,.055),transparent 38rem);
}
main{position:relative;z-index:0}
header{
  border-bottom-color:color-mix(in srgb,var(--aurea-accent) 12%,var(--aurea-border));
  box-shadow:0 12px 38px rgba(0,0,0,.13);
}
.brand{letter-spacing:.19em;text-shadow:0 2px 22px var(--aurea-glow)}
h1,h2,h3{letter-spacing:-.035em}
button,select,.tile,.logos6 button,#panel,dialog{
  -webkit-tap-highlight-color:transparent;
}
button:not(:disabled){
  transition:transform 220ms cubic-bezier(.2,.7,.2,1),background-color 220ms ease,
    border-color 220ms ease,color 220ms ease,box-shadow 220ms ease;
}
button:active:not(:disabled){transform:scale(.975)}
#theme,#update,header #clock{
  box-shadow:0 8px 24px rgba(0,0,0,.12),inset 0 1px 0 rgba(255,255,255,.035);
}
#pages{backdrop-filter:blur(22px) saturate(150%)}
#pages button.on{box-shadow:0 0 24px var(--aurea-glow),inset 0 1px 0 rgba(255,255,255,.06)}
article,.scroll,.box5,.r5,#studio5>div,.tile,.logos6 button{
  border-radius:var(--aurea-radius-lg);
  border-color:color-mix(in srgb,var(--aurea-border) 72%,transparent);
}
.tile,.logos6 button{
  overflow:hidden;
  isolation:isolate;
  background:linear-gradient(145deg,var(--aurea-glass),color-mix(in srgb,var(--aurea-surface) 94%,transparent));
  box-shadow:0 14px 36px rgba(0,0,0,.14);
}
.tile img,.cover img,.logos6 img{
  display:block;max-width:100%;object-fit:cover;object-position:center;
}
.tile img{transition:transform 420ms cubic-bezier(.2,.7,.2,1),filter 420ms ease}
.tile::after{
  content:"";position:absolute;inset:35% 0 0;z-index:0;pointer-events:none;
  background:linear-gradient(180deg,transparent,rgba(5,10,16,.72));
}
.tile>*{position:relative;z-index:1}
.cover{
  position:relative;isolation:isolate;overflow:hidden;
  min-height:clamp(300px,42vw,520px);
  border:1px solid color-mix(in srgb,var(--aurea-accent) 18%,var(--aurea-border));
  border-radius:var(--aurea-radius-xl);
  box-shadow:var(--aurea-card-depth),var(--aurea-gold-halo);
}
.cover::after{
  content:"";position:absolute;inset:0;z-index:0;pointer-events:none;
  background:linear-gradient(90deg,rgba(5,10,16,.82),rgba(5,10,16,.24) 62%,rgba(5,10,16,.08)),
    linear-gradient(0deg,rgba(5,10,16,.55),transparent 48%);
}
.cover>*{position:relative;z-index:1}
#deck6{border-radius:var(--aurea-radius-xl);overflow:hidden}
#deck6 h3{letter-spacing:-.045em;line-height:1.04;text-wrap:balance}
#cards article{
  border-radius:22px;
  box-shadow:0 14px 38px rgba(0,0,0,.16);
}
#cards article .item{border-radius:14px}
#cards article .item.active,#cards article .item.on{
  box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--aurea-accent) 46%,transparent),0 8px 22px rgba(0,0,0,.13);
}
#cards article progress{height:5px;border:0;border-radius:999px;overflow:hidden}
#tv .timeRow{
  border:1px solid color-mix(in srgb,var(--aurea-border) 78%,transparent);
  border-radius:18px;padding:8px;
  background:var(--aurea-glass);
  backdrop-filter:blur(14px) saturate(135%);
}
#tv .timeRow>button{border-radius:12px}
#tv .timeRow>button.on,#tv .axis button.on{
  box-shadow:0 0 18px var(--aurea-glow),inset 0 0 0 1px var(--aurea-accent);
}
#extra .tile,#extra .cover{border-radius:22px}
#extra .tile img{width:100%;aspect-ratio:16/9;object-fit:cover}
#extra .ma-dashboard .ma-welcome{
  border-radius:24px;
  background:linear-gradient(125deg,rgba(31,48,57,.92),rgba(17,27,36,.84));
  border:1px solid rgba(226,190,121,.18);
  box-shadow:0 18px 48px rgba(0,0,0,.20),var(--aurea-gold-halo);
}
#extra .ma-dashboard .ma-metrics>*,#extra .ma-dashboard .ma-panel{
  border-radius:18px;
  border-color:color-mix(in srgb,var(--aurea-border) 78%,transparent);
  box-shadow:0 12px 30px rgba(0,0,0,.12);
}
#extra .ma-dashboard .ma-profile-badge{
  border:1px solid color-mix(in srgb,var(--aurea-accent) 34%,var(--aurea-border));
  box-shadow:0 0 20px var(--aurea-glow);
}
#backTop,.back-to-top,.to-top,#topBtn,
button[aria-label*="arriba" i],button[title*="arriba" i]{
  border:1px solid color-mix(in srgb,var(--aurea-accent) 48%,var(--aurea-border));
  border-radius:999px;
  background:var(--aurea-glass-strong);
  color:var(--aurea-gold-soft);
  box-shadow:0 10px 28px rgba(0,0,0,.22),0 0 22px var(--aurea-glow);
  backdrop-filter:blur(14px) saturate(140%);
}
.cinema-mode,.cinema-mode main,body.cinema-mode main{
  background:#080d13!important;
}
.cinema-mode .cover,body.cinema-mode .cover{
  min-height:min(78vh,760px);
  border-radius:26px;
}
@media(hover:hover) and (prefers-reduced-motion:no-preference){
  .tile:hover img,.logos6 button:hover img{transform:scale(1.035);filter:saturate(1.06)}
  .tile:hover,.logos6 button:hover{
    transform:translateY(-4px);
    border-color:color-mix(in srgb,var(--aurea-accent) 40%,var(--aurea-border));
    box-shadow:0 22px 54px rgba(0,0,0,.24),0 0 24px var(--aurea-glow);
  }
  #backTop:hover,.back-to-top:hover,.to-top:hover,#topBtn:hover{
    transform:translateY(-3px);box-shadow:0 16px 34px rgba(0,0,0,.26),0 0 28px var(--aurea-glow);
  }
}
@media(max-width:790px){
  .cover{min-height:clamp(250px,68vw,390px);border-radius:19px}
  .cover::after{background:linear-gradient(0deg,rgba(5,10,16,.82),rgba(5,10,16,.08) 80%)}
  #deck6{border-radius:19px}
  #cards article{border-radius:17px}
  #extra .tile img{aspect-ratio:16/10}
  #backTop,.back-to-top,.to-top,#topBtn{min-width:42px;min-height:42px}
}
@media(max-width:420px){
  .cover{min-height:250px}
  #deck6 h3{font-size:clamp(27px,8vw,38px)}
}
@media(prefers-reduced-motion:reduce){
  .tile img{transition:none!important}
}


/* Áurea TV — text surfaces inherit the page background */
main :where(div,section):has(> :is(p,h1,h2,h3,h4,h5,small)):not(.tile):not(.cover):not(.ma-panel):not(.ma-welcome):not(#cards):not(:has(img,video,iframe,canvas,button,input,select,textarea)){
  background:var(--aurea-bg)!important;
  border-color:transparent!important;
  box-shadow:none!important;
}
main :where(p,h1,h2,h3,h4,h5,small,.description,.eyebrow,.section-label){
  background:transparent!important;
}
body.dark main :where(.subhead,.section-heading,.section-title,.text-block,.copy-block,.description-block,.intro-copy,.content-copy,.empty-state,.notice,.message,.info-block){
  background:var(--aurea-bg)!important;
  border-color:transparent!important;
  box-shadow:none!important;
}


/* Áurea TV — remove dark strips behind editorial text and filter rows.
   Keep the individual buttons, inputs and cards as distinct controls. */
body.dark main .bar,
body.dark main .subhead,
body.dark main .network,
body.dark main .controls,
body.dark main .section-heading,
body.dark main .section-title,
body.dark main .text-block,
body.dark main .copy-block,
body.dark main .description-block,
body.dark main .intro-copy,
body.dark main .content-copy{
  background:var(--paper)!important;
  background-color:var(--paper)!important;
  border-color:transparent!important;
  box-shadow:none!important;
}
body.dark main .bar button,
body.dark main .subhead button,
body.dark main .network button,
body.dark main .controls button,
body.dark main .controls select,
body.dark main .bar input,
body.dark main .subhead input,
body.dark main .network input,
body.dark main .controls input,
body.dark main .controls select{
  background-color:var(--card)!important;
  border-color:var(--line)!important;
}
body.dark main .bar button.on,
body.dark main .subhead button.on,
body.dark main .network button.on,
body.dark main .controls button.on{
  background-color:var(--wash)!important;
  border-color:var(--shine)!important;
}


/* Transparent wrappers for tab/filter rails across every section. */
body.dark :where(main,#app,#root,#content) :where(div,section,nav):has(> button):not(:has(article,img,video,iframe,input,select,textarea)),
body.dark :where(main,#app,#root,#content) :where(div,section,nav):has(> a):not(:has(article,img,video,iframe,input,select,textarea)){
  background:transparent!important;
  background-color:transparent!important;
  border-color:transparent!important;
  box-shadow:none!important;
}


/* Cinema filters: these are layout rails, not cards. The buttons inside
   them keep their own surface, while the rail itself reveals the page canvas. */
body.dark #extra > .controls{
  background:transparent!important;
  background-color:transparent!important;
  border:0!important;
  box-shadow:none!important;
  padding-inline:0!important;
}
body.dark #extra > .controls > button,
body.dark #extra > .controls > select{
  background-color:var(--card)!important;
  border-color:var(--line)!important;
}
body.dark #extra > .controls > button.on{
  background-color:var(--wash)!important;
  border-color:var(--shine)!important;
}


/* Programme artwork in the channel guide: use a real landscape media frame.
   The generic #cards article img rule uses contain; override it only for
   this specific image so artwork fills the frame without stretching. */
#cards article .cover{
  width:100%;
  height:auto;
  min-height:0;
  aspect-ratio:16/9;
  align-items:flex-end;
  padding:18px 20px;
  overflow:hidden;
}
#cards article .cover .photo{
  position:absolute;
  inset:0;
  z-index:-2;
  display:block;
  width:100%;
  height:100%;
  max-width:none;
  object-fit:cover!important;
  object-position:50% 34%;
}
@media(max-width:790px){
  #cards article .cover{
    height:auto;
    min-height:0;
    aspect-ratio:16/9;
    padding:15px 16px;
  }
}


/* Main navigation pages must reveal the ambient body background.
   The former opaque --paper fill created a large grey rectangle behind
   the guide, sports and cinema sections. Cards retain their own surfaces. */
body.dark #tv,
body.dark #football,
body.dark #extra{
  background:transparent!important;
  background-color:transparent!important;
}


/* Guide TV: #cards is a layout grid, not a visual card.
   Its children (#cards article) keep their individual dark surfaces. */
body.dark #tv #cards{
  background:transparent!important;
  background-color:transparent!important;
  border-color:transparent!important;
  box-shadow:none!important;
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
    final_marker = '<link rel="stylesheet" href="./design-system.css?v=12">'
    legacy_marker = '<link rel="stylesheet" href="./design-system.css?v=5">'
    if legacy_marker not in html:
        raise ValueError("No se encontró el enlace v5 del Design System tras aplicar los parches visuales")
    html = html.replace(legacy_marker, final_marker, 1)
    index.write_text(html, encoding="utf-8")

    print("Design System 2.0 aplicado: atmósfera premium, hero, tarjetas, EPG, Cine, Mi Áurea y responsive.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

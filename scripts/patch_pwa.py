#!/usr/bin/env python3
"""Patch the packaged PWA lifecycle and make stale offline EPG visible."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_TICK = "function tick(){reminders();let t=Date.now();if(t-last>=2*hr)refresh();else if(stamp!==hm(t)+day(t))preserve6()}"
SAFE_TICK = "function tick(){if(document.visibilityState!=='visible')return;reminders();let t=Date.now();if(t-last>=2*hr)refresh();else if(stamp!==hm(t)+day(t))preserve6()}"

OLD_DECL = "let msg=demo?'Demo · ':'Actualizado ',manual=!!localFile;"
SAFE_DECL = "let msg=demo?'Demo · ':'Actualizado ',manual=!!localFile,stale=false;"
OLD_FETCH = "window.readNativeGuide?await window.readNativeGuide():await (await fetch(window.GUIDE_URL||'./guide.json',{cache:'no-store',signal:AbortSignal.timeout(20000)})).json();"
SAFE_FETCH = "window.readNativeGuide?await window.readNativeGuide():await (async()=>{const response=await fetch(window.GUIDE_URL||'./guide.json',{cache:'no-store',signal:AbortSignal.timeout(20000)});stale=response.headers.get('X-Aurea-Stale')==='1';return response.json()})();"
OLD_SUCCESS = "apply(d);save(cache,JSON.stringify(d));if(manual)msg='Importado ';"
SAFE_SUCCESS = "apply(d);save(cache,JSON.stringify(d));if(stale)msg='Copia guardada · puede estar desactualizada · ';else if(manual)msg='Importado ';"

OLD_SW_CACHE = "const CACHE='aurea-shell-v10'"
SAFE_SW_CACHE = "const CACHE='aurea-shell-v11'"
OLD_SW_FALLBACK = "catch{const saved=await cache.match(asset);return saved||Response.error()}"
SAFE_SW_FALLBACK = """catch{
 const saved=await cache.match(asset);
 if(!saved)return Response.error();
 if(asset!=='./guide.json')return saved;
 const headers=new Headers(saved.headers);
 headers.set('X-Aurea-Stale','1');
 headers.set('Cache-Control','no-store');
 return new Response(await saved.arrayBuffer(),{status:saved.status,statusText:saved.statusText,headers});
}"""


def _replace_once_or_safe(content: str, old: str, safe: str, label: str) -> str:
    if content.count(safe) == 1:
        return content
    count = content.count(old)
    if count != 1:
        raise ValueError(f"No se reconoce {label}; patrón antiguo encontrado: {count}")
    return content.replace(old, safe, 1)


def patch_index_content(content: str) -> str:
    content = _replace_once_or_safe(content, OLD_TICK, SAFE_TICK, "la función tick")
    content = _replace_once_or_safe(content, OLD_DECL, SAFE_DECL, "la declaración de refresh")
    content = _replace_once_or_safe(content, OLD_FETCH, SAFE_FETCH, "la carga de guide.json")
    content = _replace_once_or_safe(content, OLD_SUCCESS, SAFE_SUCCESS, "el mensaje de actualización")
    return content


def patch_sw_content(content: str) -> str:
    content = _replace_once_or_safe(content, OLD_SW_CACHE, SAFE_SW_CACHE, "la versión de caché del Service Worker")
    content = _replace_once_or_safe(content, OLD_SW_FALLBACK, SAFE_SW_FALLBACK, "el fallback de caché del Service Worker")
    return content


def patch_content(content: str) -> str:
    """Backward-compatible alias retained for existing tests."""
    return _replace_once_or_safe(content, OLD_TICK, SAFE_TICK, "la función tick")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    web_root = args.package / "dist"
    index = web_root / "index.html"
    service_worker = web_root / "sw.js"
    original_index = index.read_text(encoding="utf-8")
    original_sw = service_worker.read_text(encoding="utf-8")
    updated_index = patch_index_content(original_index)
    updated_sw = patch_sw_content(original_sw)
    if updated_index != original_index:
        index.write_text(updated_index, encoding="utf-8")
    if updated_sw != original_sw:
        service_worker.write_text(updated_sw, encoding="utf-8")
    print("PWA: ciclo de actualización protegido; las guías servidas desde caché se identifican como potencialmente desactualizadas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

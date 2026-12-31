#!/usr/bin/env python3
"""Patch the packaged PWA lifecycle and apply verified Movistar live-slot labels."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_TICK = "function tick(){reminders();let t=Date.now();if(t-last>=2*hr)refresh();else if(stamp!==hm(t)+day(t))preserve6()}"
SAFE_TICK = "function tick(){reminders();if(document.visibilityState!=='visible')return;let t=Date.now();if(t-last>=hr)refresh();else if(stamp!==hm(t)+day(t))preserve6()}"
LEGACY_SAFE_TICK = "function tick(){if(document.visibilityState!=='visible')return;reminders();let t=Date.now();if(t-last>=2*hr)refresh();else if(stamp!==hm(t)+day(t))preserve6()}"

OLD_DECL = "let msg=demo?'Demo · ':'Actualizado ',manual=!!localFile;"
SAFE_DECL = "let msg=demo?'Demo · ':'Actualizado ',manual=!!localFile,stale=false;"
OLD_FETCH = "window.readNativeGuide?await window.readNativeGuide():await (await fetch(window.GUIDE_URL||'./guide.json',{cache:'no-store',signal:AbortSignal.timeout(20000)})).json();"
SAFE_FETCH = "window.readNativeGuide?await window.readNativeGuide():await (async()=>{const response=await fetch(window.GUIDE_URL||'./guide.json',{cache:'no-store',signal:AbortSignal.timeout(20000)});stale=response.headers.get('X-Aurea-Stale')==='1';return response.json()})();"
OLD_SUCCESS = "apply(d);save(cache,JSON.stringify(d));if(manual)msg='Importado ';"
SAFE_SUCCESS = "apply(d);save(cache,JSON.stringify(d));renderEpgCoverage(stale);if(stale)msg='Copia guardada · puede estar desactualizada · ';else if(manual)msg='Importado ';"
OLD_CATCH_CACHE = "try{let cached=JSON.parse(get(cache));if(!data.updated||cached.updated>data.updated)apply(cached)}catch{}"
SAFE_CATCH_CACHE = "try{let cached=JSON.parse(get(cache));if(!data.updated||cached.updated>data.updated){apply(cached);renderEpgCoverage(true)}}catch{}"
OLD_LOAD = "$('load').onclick=()=>$('file').click();"
SAFE_LOAD = """function renderEpgCoverage(stale=false){
 const status=document.getElementById('epg-status');
 if(!status)return;
 const guideChannels=Array.isArray(data.channels)?data.channels:[];
 const guideByName=new Map(guideChannels.map(channel=>[channel.name,channel]));
 const channels=(Array.isArray(catalog)?catalog:[]).map(item=>({...item,...(guideByName.get(item.name)||{shows:[]})}));
 const now=Date.now();
 const validShow=show=>show&&Number.isFinite(show.start)&&Number.isFinite(show.end)&&show.start<show.end&&show.end>now;
 const ready=channels.filter(channel=>Array.isArray(channel.shows)&&channel.shows.some(validShow));
 const missing=channels.filter(channel=>!Array.isArray(channel.shows)||!channel.shows.some(validShow));
 const programmeCount=channels.reduce((total,channel)=>total+(Array.isArray(channel.shows)?channel.shows.filter(validShow).length:0),0);
 const total=channels.length,percentage=total?Math.round(ready.length*100/total):0;
 status.textContent=(stale?'Copia local · ':'Guía disponible · ')+ready.length+'/'+total+' canales ('+percentage+'%) · '+programmeCount+' emisiones vigentes/futuras';
 const details=document.getElementById('epg-coverage');
 const list=document.getElementById('epg-missing');
 if(details&&list){
  const summary=details.querySelector('summary');
  if(summary)summary.textContent=missing.length?'Ver '+missing.length+' canales sin programación':'Todos los canales tienen programación';
  const sources=(Array.isArray(data.health)?data.health:[]).filter(source=>Array.isArray(source.channel_diagnostics));
  list.textContent=missing.length?missing.map(channel=>{
   const reports=sources.map(source=>{
    const diagnosis=source.channel_diagnostics.find(item=>item.channel===channel.name);
    if(!diagnosis)return '';
    if(diagnosis.status==='source_error')return source.name+': error al consultar';
    if(diagnosis.status==='partial_source_error')return source.name+': datos válidos, con errores parciales ('+(diagnosis.source_errors||0)+')';
    if(diagnosis.status==='excluded_unverified_source')return source.name+': asociación excluida por datos incoherentes';
    if(diagnosis.status==='no_source_mapping')return source.name+': sin correspondencia';
    if(diagnosis.status==='identity_mismatch')return source.name+': ID rechazado porque el rótulo no coincide';
    if(['mapped_but_empty','mapped_no_programmes','no_valid_events'].includes(diagnosis.status))return source.name+': mapeado, sin emisiones válidas';
    if(['has_valid_events','has_data'].includes(diagnosis.status)){let n=diagnosis.valid_events??diagnosis.xmltv_valid_in_window??diagnosis.html_valid_in_window??0;return source.name+': datos válidos ('+n+')'}
    if(diagnosis.status==='skipped_covered')return source.name+': consulta omitida por cobertura existente';
    return source.name+': '+diagnosis.status;
   }).filter(Boolean);
   return channel.name+' — '+(reports.length?reports.join('; '):'sin diagnóstico individual disponible');
  }).join('\\n'):'No hay canales pendientes.';
 }
 const sourceList=document.getElementById('epg-source-list');
 if(sourceList){
  const format=value=>Number.isFinite(value)?new Date(value).toLocaleString('es-ES',{dateStyle:'short',timeStyle:'short'}):'sin dato';
  sourceList.textContent=(Array.isArray(data.health)?data.health:[]).map(source=>{
   const parts=['última consulta: '+format(source.last_checked_at),'último éxito: '+format(source.last_success_at)];
   const requestOk=typeof source.request_ok==='boolean'?source.request_ok:
    Number.isFinite(source.requests_ok)?source.requests_ok>0:
    Number.isFinite(source.segments_ok)?source.segments_ok>0:source.ok!==false;
   if(Number.isFinite(source.requests_ok)&&Number.isFinite(source.requests_total))parts.push('consultas: '+source.requests_ok+'/'+source.requests_total);
   if(Number.isFinite(source.request_coverage_percent))parts.push('cobertura de consultas: '+source.request_coverage_percent+'%');
   const partialErrors=source.degraded===true||(Number.isFinite(source.request_errors_count)&&source.request_errors_count>0)||
    (Number.isFinite(source.segments_failed)&&source.segments_failed>0)||
    (Number.isFinite(source.html_errors)&&source.html_errors>0);
   if(Number.isFinite(source.request_errors_count)&&source.request_errors_count>0)parts.push('consultas fallidas: '+source.request_errors_count);
   if(Number.isFinite(source.segments_ok))parts.push('segmentos: '+source.segments_ok+(Number.isFinite(source.segments_total)?'/'+source.segments_total:''));
   if(Number.isFinite(source.segments_failed)&&source.segments_failed>0)parts.push('segmentos fallidos: '+source.segments_failed);
   if(Number.isFinite(source.html_errors)&&source.html_errors>0)parts.push('consultas de páginas fallidas: '+source.html_errors);
   if(Number.isFinite(source.count))parts.push('canales con datos: '+source.count);
   if(Number.isFinite(source.channels_with_programmes))parts.push('canales con programación: '+source.channels_with_programmes);
   if(Number.isFinite(source.source_channels_mapped))parts.push('canales asociados: '+source.source_channels_mapped);
   if(Number.isFinite(source.parsed_programmes))parts.push('programas analizados: '+source.parsed_programmes);
   if(Number.isFinite(source.added_programmes))parts.push('programas añadidos: '+source.added_programmes);
   if(Number.isFinite(source.verified_aliases_enabled))parts.push('alias verificados: '+source.verified_aliases_enabled);
   if(Number.isFinite(source.identity_mismatches)&&source.identity_mismatches>0)parts.push('conflictos de identidad: '+source.identity_mismatches);
   const identityMismatchChannels=(Array.isArray(source.identity_mismatch_channels)?source.identity_mismatch_channels:[]).filter(item=>item&&item.source_id);
   if(identityMismatchChannels.length){
    const summary=identityMismatchChannels.slice(0,8).map(item=>item.source_id+' ('+(item.display_name||'sin rótulo')+')').join(' / ');
    parts.push('IDs rechazados por identidad: '+summary+(identityMismatchChannels.length>8?' · +'+(identityMismatchChannels.length-8)+' más':''));
   }
   const excludedCount=source.excluded_channel_ids&&typeof source.excluded_channel_ids==='object'?Object.keys(source.excluded_channel_ids).length:0;
   if(excludedCount)parts.push('IDs excluidos por identidad: '+excludedCount);
   const unmatched=(Array.isArray(source.unmatched_sports_channels)?source.unmatched_sports_channels:[]).filter(item=>item&&item.source_id&&Number(item.current_or_upcoming_rows)>0&&!/^ES\\s*[-:]\\s*LALIGA\\s*-/i.test(item.display_name||''));
   if(unmatched.length){
    const summary=unmatched.slice(0,8).map(item=>{const titles=(Array.isArray(item.sample_titles)?item.sample_titles:[]).filter(Boolean).slice(0,2).join(' / ');return (item.display_name||item.source_id)+' ['+item.source_id+'] '+item.current_or_upcoming_rows+' horarios'+(titles?' · '+titles:'')}).join(' | ');
    parts.push('canales deportivos sin asociación: '+summary+(unmatched.length>8?' · +'+(unmatched.length-8)+' más':''));
   }
   if(source.coverage_ok===false)parts.push('sin programación válida en esta fuente');
   if(source.last_error)parts.push('error: '+source.last_error);
   return source.name+': '+(requestOk?(partialErrors?'respuesta parcial':'consulta correcta'):'error de consulta')+' · '+parts.join(' · ');
  }).join('\\n')||'No hay diagnósticos de fuentes disponibles.';
 }
}
$('load').onclick=()=>$('file').click();"""

OLD_DATA = "data={health:d.health,updated:d.updated,channels,matched:d.matched,logos:d.logos||{},crests:d.crests||{},covers:d.covers||{},matches:Array.isArray(d.matches)?d.matches.filter(m=>typeof m.home==='string'&&typeof m.away==='string'&&Array.isArray(m.channels)&&Number.isFinite(m.start)&&Number.isFinite(m.end)):[]};indexData(d);repeat3()"
SAFE_DATA = "data={health:d.health,updated:d.updated,channels,matched:d.matched,liveNow:d.live_now||{},logos:d.logos||{},crests:d.crests||{},covers:d.covers||{},matches:Array.isArray(d.matches)?d.matches.filter(m=>typeof m.home==='string'&&typeof m.away==='string'&&Array.isArray(m.channels)&&Number.isFinite(m.start)&&Number.isFinite(m.end)):[]};indexData(d);repeat3()"

OLD_RENDER = "let cur=shows.find(p=>p.start<=now&&now<p.end),next=shows.find(p=>p.start>now),search=q&&!norm([name,category,sub,...catalog[i].aliases].join(' ')).includes(q);"
SAFE_RENDER = "let liveNow=data.liveNow?.[i],liveActive=!offset&&liveNow&&Number.isFinite(liveNow.observed_at)&&Number.isFinite(liveNow.valid_until)&&now>=liveNow.observed_at&&now<liveNow.valid_until&&now-liveNow.observed_at<90*60000,cur=liveActive?{title:liveNow.title}:shows.find(p=>p.start<=now&&now<p.end),next=shows.find(p=>p.start>now),search=q&&!norm([name,category,sub,...catalog[i].aliases].join(' ')).includes(q);"
OLD_NOTE = "let note=!shows.length?data.matched?.includes(i)?'Sin emisiones anunciadas':'Sin fuente verificada':'Sin emisión programada ahora';"
SAFE_NOTE = "let sourceDiagnostics=(Array.isArray(data.health)?data.health:[]).filter(source=>Array.isArray(source.channel_diagnostics)).map(source=>source.channel_diagnostics.find(item=>item.channel===name)).filter(Boolean),note=!shows.length?(sourceDiagnostics.some(item=>item.status==='source_error')?'Una o más fuentes no respondieron':sourceDiagnostics.some(item=>['mapped_but_empty','mapped_no_programmes','no_valid_events'].includes(item.status))?'Fuentes consultadas sin emisiones válidas en esta ventana':'Sin programación disponible en la guía'):'Sin emisión programada ahora';"
OLD_SEARCH = "if(search&&!items.length)return '';"
SAFE_SEARCH = "if(search&&!items.length&&!(liveActive&&norm(liveNow.title).includes(q)))return '';"
OLD_BLOCK = "let block=(p,live)=>p?"
OLD_SOURCES = "<div id=\"sources\">Fuentes de programación · <a href=\"https://github.com/davidmuma/EPG_dobleM\" target=\"_blank\" rel=\"noopener\">EPG dobleM</a> · <a href=\"https://epgshare01.online/epgshare01/\" target=\"_blank\" rel=\"noopener\">EPGShare</a> · <a href=\"https://www.tdtchannels.com/\" target=\"_blank\" rel=\"noopener\">TDTChannels</a></div>"
SAFE_SOURCES = "<div id=\"sources\">Fuentes de programación · <a href=\"https://github.com/davidmuma/EPG_dobleM\" target=\"_blank\" rel=\"noopener\">EPG dobleM</a> · <a href=\"https://epgshare01.online/epgshare01/\" target=\"_blank\" rel=\"noopener\">EPGShare</a> · <a href=\"https://www.tdtchannels.com/\" target=\"_blank\" rel=\"noopener\">TDTChannels</a> · <a href=\"https://www.orange.es/tv/guia-tv\" target=\"_blank\" rel=\"noopener\">Orange TV</a> · <a href=\"https://www.movistarplus.es/programacion-tv\" target=\"_blank\" rel=\"noopener\">Movistar Plus</a> · <a href=\"https://teleonline.org/guia-tv/\" target=\"_blank\" rel=\"noopener\">Teleonline</a> · <a href=\"https://github.com/JoomBall/miEPG-src\" target=\"_blank\" rel=\"noopener\">JoomBall</a> · <a href=\"https://www.free-epg.de/api/epg/es.xml.gz\" target=\"_blank\" rel=\"noopener\">FreeEPG España</a> · <a href=\"https://www.open-epg.com/files/spain.xml.gz\" target=\"_blank\" rel=\"noopener\">Open-EPG España · diario</a> · <small id=\"epg-status\" aria-live=\"polite\">Cargando cobertura de la guía…</small> · <details id=\"epg-coverage\" style=\"display:inline-block;text-align:left;vertical-align:top\"><summary>Ver canales sin programación</summary><small id=\"epg-missing\" style=\"display:block;max-width:min(760px,88vw);max-height:min(65vh,480px);overflow:auto;overscroll-behavior:contain;overflow-wrap:anywhere;white-space:normal;line-height:1.6;margin:4px auto\">Comprobando canales…</small></details> · <details id=\"epg-source-health\" style=\"display:inline-block;text-align:left;vertical-align:top\"><summary>Última actualización de fuentes</summary><small id=\"epg-source-list\" style=\"display:block;max-width:min(760px,88vw);max-height:min(65vh,480px);overflow:auto;overscroll-behavior:contain;overflow-wrap:anywhere;white-space:pre-line;line-height:1.6;margin:4px auto\">Comprobando fuentes…</small></details></div>"
SAFE_BLOCK = "let block=(p,live)=>live&&liveActive?\x60<h3 tabindex=\"0\">\x24{esc(liveNow.title)}</h3><div class=\"row\"><time>En emisión · detectado por Movistar a las \x24{hm(liveNow.observed_at)}</time></div>\x60:p?"

OLD_GRID = "let p=data.channels[i].shows.find(q=>offset?day(q.start)===dateAt(offset):live(q));return '<button "
SAFE_GRID = "let liveState=data.liveNow?.[i],fresh=!offset&&liveState&&Date.now()>=liveState.observed_at&&Date.now()<liveState.valid_until&&Date.now()-liveState.observed_at<90*60000,p=fresh?{title:liveState.title}:data.channels[i].shows.find(q=>offset?day(q.start)===dateAt(offset):live(q));return '<button "

OLD_TEAM = """let team=n=>'<div class="side" style="--club:'+color6(n)+'"><button data-star="'+attr('t:'+n)+'" aria-label="Seguir '+attr(n)+'">'+crest(n)+'<span>'+esc(n)+'</span><small>'+(has('t:'+n)?'★ Siguiendo':'☆ Seguir')+'</small></button></div>';"""
SAFE_TEAM = """let team=n=>{let key='t:'+n,on=has(key);return '<div class="side" style="--club:'+color6(n)+'"><button data-star="'+attr(key)+'" aria-label="'+(on?'Dejar de seguir ':'Seguir ')+attr(n)+'" aria-pressed="'+on+'">'+crest(n)+'<span>'+esc(n)+'</span><small>'+(on?'★ Siguiendo':'☆ Seguir')+'</small></button></div>'};"""

OLD_SW_CACHE = "const CACHE='aurea-shell-v10'"
PREVIOUS_SW_CACHE = "const CACHE='aurea-shell-v19'"
PREVIOUS_SW_CACHE_V20 = "const CACHE='aurea-shell-v20'"
PREVIOUS_SW_CACHE_V21 = "const CACHE='aurea-shell-v21'"
PREVIOUS_SW_CACHE_V22 = "const CACHE='aurea-shell-v22'"
PREVIOUS_SW_CACHE_V23 = "const CACHE='aurea-shell-v23'"
PREVIOUS_SW_CACHE_V24 = "const CACHE='aurea-shell-v24'"
SAFE_SW_CACHE = "const CACHE='aurea-shell-v25'"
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
    if label == "la función tick" and content.count(LEGACY_SAFE_TICK) == 1:
        return content.replace(LEGACY_SAFE_TICK, safe, 1)
    count = content.count(old)
    if count != 1:
        raise ValueError(f"No se reconoce {label}; patrón antiguo encontrado: {count}")
    return content.replace(old, safe, 1)


def patch_index_content(content: str) -> str:
    patches = [
        (OLD_TICK, SAFE_TICK, "la función tick"),
        (OLD_DECL, SAFE_DECL, "la declaración de refresh"),
        (OLD_FETCH, SAFE_FETCH, "la carga de guide.json"),
        (OLD_SUCCESS, SAFE_SUCCESS, "el mensaje de actualización"),
        (OLD_LOAD, SAFE_LOAD, "el diagnóstico desplegable de cobertura EPG"),
        (OLD_DATA, SAFE_DATA, "el almacenamiento del estado de emisión"),
        (OLD_RENDER, SAFE_RENDER, "la selección del programa actual"),
        (OLD_NOTE, SAFE_NOTE, "el mensaje de canal sin programación"),
        (OLD_SEARCH, SAFE_SEARCH, "el filtro del programa en emisión"),
        (OLD_BLOCK, SAFE_BLOCK, "la tarjeta del programa en emisión"),
        (OLD_SOURCES, SAFE_SOURCES, "el listado visible de fuentes EPG"),
        (OLD_CATCH_CACHE, SAFE_CATCH_CACHE, "el resumen de guía desde caché local"),
    ]
    for old, safe, label in patches:
        content = _replace_once_or_safe(content, old, safe, label)
    return content


def patch_elite_content(content: str) -> str:
    return _replace_once_or_safe(content, OLD_GRID, SAFE_GRID, "la tarjeta compacta de canal")


def patch_plus_content(content: str) -> str:
    return _replace_once_or_safe(content, OLD_TEAM, SAFE_TEAM, "el estado accesible de seguimiento de equipos")


def patch_sw_content(content: str) -> str:
    if content.count(SAFE_SW_CACHE) == 1:
        pass
    elif content.count(PREVIOUS_SW_CACHE_V24) == 1:
        content = content.replace(PREVIOUS_SW_CACHE_V24, SAFE_SW_CACHE, 1)
    elif content.count(PREVIOUS_SW_CACHE_V23) == 1:
        content = content.replace(PREVIOUS_SW_CACHE_V23, SAFE_SW_CACHE, 1)
    elif content.count(PREVIOUS_SW_CACHE_V22) == 1:
        content = content.replace(PREVIOUS_SW_CACHE_V22, SAFE_SW_CACHE, 1)
    elif content.count(PREVIOUS_SW_CACHE_V21) == 1:
        content = content.replace(PREVIOUS_SW_CACHE_V21, SAFE_SW_CACHE, 1)
    elif content.count(PREVIOUS_SW_CACHE_V20) == 1:
        content = content.replace(PREVIOUS_SW_CACHE_V20, SAFE_SW_CACHE, 1)
    elif content.count(PREVIOUS_SW_CACHE) == 1:
        content = content.replace(PREVIOUS_SW_CACHE, SAFE_SW_CACHE, 1)
    else:
        content = _replace_once_or_safe(
            content, OLD_SW_CACHE, SAFE_SW_CACHE, "la versión de caché del Service Worker"
        )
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
    elite = web_root / "elite.js"
    plus = web_root / "plus.js"
    service_worker = web_root / "sw.js"
    original_index = index.read_text(encoding="utf-8")
    original_elite = elite.read_text(encoding="utf-8")
    original_plus = plus.read_text(encoding="utf-8")
    original_sw = service_worker.read_text(encoding="utf-8")
    updated_index = patch_index_content(original_index)
    updated_elite = patch_elite_content(original_elite)
    updated_plus = patch_plus_content(original_plus)
    updated_sw = patch_sw_content(original_sw)
    if updated_index != original_index:
        index.write_text(updated_index, encoding="utf-8")
    if updated_elite != original_elite:
        elite.write_text(updated_elite, encoding="utf-8")
    if updated_plus != original_plus:
        plus.write_text(updated_plus, encoding="utf-8")
    if updated_sw != original_sw:
        service_worker.write_text(updated_sw, encoding="utf-8")
    print("PWA: caché offline marcada; emisión en directo validada; seguimiento de equipos accesible.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

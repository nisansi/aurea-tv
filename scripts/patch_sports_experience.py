#!/usr/bin/env python3
"""Add Áurea's personal sports dashboard, discovery tools and calendar exports."""
from __future__ import annotations
import argparse, re
from pathlib import Path

MARKER = "/* AUREA_SPORTS_EXPERIENCE_V1 */"
INJECTED = r"""
/* AUREA_SPORTS_EXPERIENCE_V1 */
const __aureaSportsExperience = (() => {
 let active='journey',compareA='',compareB='',spoilers=false;
 try{spoilers=localStorage.getItem('aurea-sport-spoilers')==='1'}catch(_){}
 const arr=x=>Array.isArray(x)?x:[];
 const entries=()=>{
  const games=arr(matches).map(m=>({id:'m:'+m.idx,kind:'game',start:+m.start,end:+m.end,title:m.home+' – '+m.away,sub:m.league||'Partido',channels:arr(m.channels),live:schedules[m.idx]?.state==='in'||live(m),done:schedules[m.idx]?.state==='post',score:schedules[m.idx]?.score||'',m}));
  const rx=/f[uú]tbol|football|laliga|champions|baloncesto|basket|nba|acb|euroliga|formula\\s*1|f[oó]rmula\\s*1|motogp|tenis|atp|wta|wimbledon|roland garros|boxeo|ufc|ciclismo|cycling|tour de france|giro|vuelta/i;
  const tv=arr(events).filter(p=>rx.test([p.title,p.genre,catalog[p.i]?.name,catalog[p.i]?.category].join(' '))).map(p=>({id:'p:'+p.id,kind:'tv',start:+p.start,end:+p.end,title:p.title,sub:(catalog[p.i]?.name||'Canal')+' · '+(p.genre||'Deportes'),channels:[catalog[p.i]?.name].filter(Boolean),live:live(p),done:p.end<=Date.now(),p}));
  return [...games,...tv].filter(x=>Number.isFinite(x.start)&&Number.isFinite(x.end)&&x.end>x.start).sort((a,b)=>a.start-b.start);
 };
 const dayStart=t=>{let d=new Date(t);d.setHours(0,0,0,0);return d.getTime()};
 const addDay=(t,n)=>{let d=new Date(t);d.setDate(d.getDate()+n);d.setHours(0,0,0,0);return d.getTime()};
 const sameDay=(a,b)=>new Date(a).toDateString()===new Date(b).toDateString();
 const time=t=>hm(t);
 const status=x=>x.live?'<span class="spx-status live"><i></i> En directo</span>':x.done?'<span class="spx-status done">Finalizado</span>':'<span class="spx-status next">Próximo</span>';
 const launch=x=>x.kind==='game'?'data-game="'+attr(String(x.m.idx))+'"':'data-prog="'+attr(String(x.p.id))+'"';
 const channels=names=>{const ids=unique(arr(names).map(n=>catalog.findIndex(c=>c.name===n)).filter(i=>i>=0));return ids.length?ids.map(i=>channel(i)).join(''):'<small class="spx-muted">Sin canal confirmado</small>'};
 const card=x=>'<article class="spx-entry"><button class="spx-entry-main" '+launch(x)+'><time>'+time(x.start)+'</time><span><b>'+esc(x.title)+'</b><small>'+esc(x.sub)+' · '+esc(labelDate(x.start))+'</small></span>'+status(x)+'</button><div class="spx-entry-foot"><small>'+esc(x.channels.join(' · '))+'</small><button data-spx-export="'+attr(x.id)+'">＋ Calendario</button></div></article>';
 const empty=(icon,title,desc)=>'<div class="spx-empty"><span>'+icon+'</span><b>'+esc(title)+'</b><small>'+esc(desc)+'</small></div>';
 const today=()=>{const a=dayStart(Date.now()),b=addDay(a,1);return entries().filter(x=>x.start<b&&x.end>a)};
 const next=(hours=24)=>entries().filter(x=>x.end>Date.now()&&x.start<Date.now()+hours*3600000);
 const liveNow=()=>entries().filter(x=>x.live&&!x.done);
 const journey=()=>{const xs=today(),n=xs.filter(x=>x.start>Date.now()).length,l=xs.filter(x=>x.live&&!x.done).length;return '<div class="spx-head"><div><i>TU DÍA DEPORTIVO</i><h3>Mi jornada.</h3><p>'+esc(new Intl.DateTimeFormat('es-ES',{weekday:'long',day:'numeric',month:'long'}).format(new Date()))+' · Todo lo que puedes seguir hoy.</p></div><b>'+xs.length+' <small>eventos</small><br>'+l+' <small>en directo</small><br>'+n+' <small>por empezar</small></b></div><div class="spx-list">'+(xs.length?xs.map(card).join(''):empty('◷','Hoy no hay eventos deportivos en la guía','Las emisiones aparecerán cuando se publiquen en la programación.'))+'</div>'};
 const radar=()=>{const l=liveNow(),n=next(18).filter(x=>!x.live&&!x.done).slice(0,7);return '<div class="spx-head"><div><i>SEÑAL EN TIEMPO REAL</i><h3>Radar deportivo.</h3><p>Directos detectados y próximos eventos confirmados.</p></div><b class="spx-live-count">'+l.length+' LIVE</b></div><div class="spx-two"><section><h4>Ahora mismo</h4><div class="spx-list">'+(l.length?l.map(card).join(''):empty('◉','No hay directos detectados','El radar utiliza estados recibidos del proveedor y de la guía.'))+'</div></section><section><h4>Próximas 18 horas</h4><div class="spx-list">'+(n.length?n.map(card).join(''):empty('↗','Sin próximos eventos','No hay horarios confirmados en esta ventana.'))+'</div></section></div>'};
 const watch=()=>{const map=new Map();next(72).forEach(x=>x.channels.forEach(n=>{if(!map.has(n))map.set(n,[]);map.get(n).push(x)}));const rows=[...map.entries()].sort((a,b)=>a[0].localeCompare(b[0],'es'));return '<div class="spx-head"><div><i>DE LA PISTA A TU PANTALLA</i><h3>Dónde verlo.</h3><p>Canales asociados a los partidos y emisiones presentes en la guía.</p></div><b>'+rows.length+' <small>canales</small></b></div><div class="spx-watch">'+(rows.length?rows.map(([name,xs])=>'<article><b>'+esc(name)+'</b><small>'+xs.length+' eventos</small>'+xs.slice(0,4).map(x=>'<button '+launch(x)+'><time>'+time(x.start)+'</time>'+esc(x.title)+'</button>').join('')+'<div>'+channels([name])+'</div></article>').join(''):empty('▣','Sin canales asociados','Solo mostramos canales presentes en los datos recibidos.'))+'</div><p class="spx-note">La asociación indica programación detectada; no garantiza derechos de emisión ni disponibilidad fuera de tu suscripción.</p>'};
 const myTeams=()=>{const followed=unique(arr(matches).flatMap(m=>[m.home,m.away]).filter(n=>n&&has('t:'+n)));const games=next(24*14).filter(x=>x.kind==='game'&&(has('t:'+x.m.home)||has('t:'+x.m.away)));return '<div class="spx-head"><div><i>TU CLUB · TU SEGUIMIENTO</i><h3>Mis equipos.</h3><p>Partidos próximos y equipos que has marcado como favoritos.</p></div><b>'+followed.length+' <small>seguidos</small></b></div>'+(followed.length?'<div class="spx-followed">'+followed.map(n=>'<button data-star="t:'+attr(n)+'">'+crest(n)+'<b>'+esc(n)+'</b><small>Siguiendo · Quitar ×</small></button>').join('')+'</div>':'<div class="spx-empty"><span>☆</span><b>Aún no sigues a ningún equipo</b><small>Marca la estrella de un equipo en cualquier partido para crear tu zona personal.</small></div>')+'<h4 class="spx-upcoming-title">Próximos partidos</h4><div class="spx-list">'+(games.length?games.map(card).join(''):empty('◷','Sin partidos próximos de tus equipos','Los nuevos encuentros aparecerán aquí en cuanto se publiquen.'))+'</div>'};
 const calendar=()=>{const base=dayStart(Date.now()),xs=entries().filter(x=>x.end>Date.now()&&x.start<addDay(base,7));return '<div class="spx-head"><div><i>PRÓXIMOS SIETE DÍAS</i><h3>Tu calendario.</h3><p>Exporta cualquier partido o emisión a tu calendario personal.</p></div><b>'+xs.length+' <small>eventos</small></b></div><div class="spx-days">'+Array.from({length:7},(_,i)=>{const d=addDay(base,i),found=xs.filter(x=>sameDay(x.start,d));return '<section><div><b>'+new Intl.DateTimeFormat('es-ES',{weekday:'short'}).format(new Date(d))+'</b><small>'+new Intl.DateTimeFormat('es-ES',{day:'2-digit',month:'short'}).format(new Date(d))+'</small><i>'+found.length+'</i></div><article>'+(found.length?found.map(x=>'<div class="spx-day-event"><button '+launch(x)+'><time>'+time(x.start)+'</time><b>'+esc(x.title)+'</b><small>'+esc(x.sub)+'</small></button><button data-spx-export="'+attr(x.id)+'">＋</button></div>').join(''):'<small>Sin eventos publicados</small>')+'</article></section>'}).join('')+'</div>'};
 const teamNames=()=>unique(arr(matches).flatMap(m=>[m.home,m.away]).filter(Boolean)).sort();
 const result=m=>{const s=schedules[m.idx];if(s?.state!=='post')return null;const p=String(s.score||'').match(/(\d+)\s*[–-]\s*(\d+)/);return p?[+p[1],+p[2]]:null};
 const record=name=>{const r={pj:0,v:0,e:0,d:0,gf:0,gc:0,pts:0};arr(matches).forEach(m=>{if(m.home!==name&&m.away!==name)return;const s=result(m);if(!s)return;const home=m.home===name,a=s[home?0:1],b=s[home?1:0];r.pj++;r.gf+=a;r.gc+=b;if(a>b){r.v++;r.pts+=3}else if(a===b){r.e++;r.pts++}else r.d++});return r};
 const recordCard=(name,side)=>{const r=record(name);return '<article class="spx-record"><i>EQUIPO '+side+'</i><h4>'+esc(name||'—')+'</h4><b class="spx-points">'+r.pts+' <small>puntos</small></b><div>'+[['PJ',r.pj],['V',r.v],['E',r.e],['D',r.d],['GF',r.gf],['GC',r.gc]].map(x=>'<span><b>'+x[1]+'</b><small>'+x[0]+'</small></span>').join('')+'</div><small>Solo resultados finales publicados.</small></article>'};
 const compare=()=>{const names=teamNames();if(!compareA)compareA=names[0]||'';if(!compareB)compareB=names.find(x=>x!==compareA)||names[0]||'';const select=(key,val)=>'<label>Equipo '+key.toUpperCase()+'<select data-spx-team="'+key+'">'+names.map(n=>'<option value="'+attr(n)+'" '+(n===val?'selected':'')+'>'+esc(n)+'</option>').join('')+'</select></label>';return '<div class="spx-head"><div><i>COMPARATIVA CON DATOS PUBLICADOS</i><h3>Cara a cara.</h3><p>Balance calculado únicamente con marcadores finales disponibles.</p></div></div>'+(names.length>1?'<div class="spx-selects">'+select('a',compareA)+select('b',compareB)+'</div><div class="spx-records">'+recordCard(compareA,'A')+recordCard(compareB,'B')+'</div>':empty('⇄','Aún no hay suficientes equipos','Cuando existan enfrentamientos, aparecerá aquí el comparador.'))};
 const intelligence=()=>{const xs=today(),l=xs.filter(x=>x.live&&!x.done),n=xs.filter(x=>x.start>Date.now()).sort((a,b)=>a.start-b.start),f=xs.filter(x=>x.done),chs=unique(xs.flatMap(x=>x.channels));const facts=[];if(l.length)facts.push(l.length+' evento(s) en directo');if(n[0])facts.push('próximo inicio: '+n[0].title+' a las '+time(n[0].start));if(f.length)facts.push(f.length+' evento(s) finalizado(s)');if(chs.length)facts.push(chs.length+' canal(es) deportivos');return '<div class="spx-head"><div><i>ÁUREA INTELLIGENCE · DATOS, NO PREDICCIONES</i><h3>La lectura del día.</h3><p>Resumen basado en agenda, marcadores y programación disponible.</p></div><b class="spx-ai">AI</b></div><div class="spx-summary"><strong>'+(xs.length?xs.length+' eventos deportivos detectados':'Sin eventos confirmados hoy')+'</strong><p>'+(facts.length?esc(facts.join(' · '))+'.':'No hay suficiente programación publicada para un resumen más detallado.')+'</p></div><div class="spx-facts">'+[['Directos',l.length],['Próximos',n.length],['Finalizados',f.length],['Canales',chs.length]].map(x=>'<span><b>'+x[1]+'</b><small>'+x[0]+'</small></span>').join('')+'</div><p class="spx-note">Este panel describe datos recibidos. No genera pronósticos ni inventa estadísticas; puede quedar incompleto si el proveedor no ha actualizado un evento.</p>'};
 const mosaic=()=>{const xs=next(72).filter(x=>x.kind==='game').slice(0,8);return '<div class="spx-head"><div><i>VARIAS CANCHAS · UNA PANTALLA</i><h3>Multiview.</h3><p>Prepara encuentros en el mosaico de Áurea Studio.</p></div></div><div class="spx-mosaic">'+(xs.length?xs.map(x=>'<article><small>'+esc(x.sub)+' · '+time(x.start)+'</small><b>'+esc(x.title)+'</b><button data-spx-mosaic="'+attr(String(x.m.idx))+'">＋ Añadir al mosaico</button><button data-game="'+attr(String(x.m.idx))+'">Abrir partido ↗</button></article>').join(''):empty('▦','Sin partidos próximos','Cuando haya encuentros publicados podrás prepararlos para el mosaico.'))+'</div><p class="spx-note">Usa la función de mosaico existente. La reproducción depende de las fuentes y canales configurados.</p>'};
 const views={journey,teams:myTeams,radar,watch,calendar,compare,intelligence,mosaic};
 const tabs=[['journey','Mi jornada'],['teams','Mis equipos'],['radar','Radar'],['watch','Dónde verlo'],['calendar','Calendario'],['compare','Comparar'],['intelligence','Áurea IQ'],['mosaic','Multiview']];
 function mount(){const root=document.getElementById('football'),bar=root?.querySelector('.spro-toolbar');if(!root||!bar)return;root.classList.toggle('spx-spoiler-mode',spoilers);document.body.classList.toggle('spx-spoiler-mode',spoilers);root.querySelector('#spx-board')?.remove();bar.insertAdjacentHTML('afterend','<section id="spx-board" class="spx-board"><div class="spx-top"><div><i>CENTRO DE CONTROL</i><b>Todo tu deporte. A tu manera.</b></div><button data-spx-spoilers aria-pressed="'+spoilers+'">'+(spoilers?'Marcadores ocultos':'Ocultar spoilers')+'</button></div><nav>'+tabs.map(([id,label])=>'<button data-spx-tab="'+id+'" aria-pressed="'+(active===id)+'">'+label+'</button>').join('')+'</nav><div class="spx-panel">'+(views[active]||journey)()+'</div></section>')}
 function select(tab){if(views[tab]){active=tab;mount()}}
 function toggleSpoilers(){spoilers=!spoilers;try{localStorage.setItem('aurea-sport-spoilers',spoilers?'1':'0')}catch(_){};mount()}
 function exportEvent(id){const x=entries().find(e=>e.id===id);if(!x||!Number.isFinite(x.start)||!Number.isFinite(x.end)||x.end<=x.start)return;const utc=t=>new Date(t).toISOString().replace(/[-:]/g,'').replace(/\.\d{3}Z$/,'Z');const clean=s=>String(s||'').replace(/\\/g,'\\\\').replace(/\r?\n/g,'\\n').replace(/,/g,'\\,').replace(/;/g,'\\;');const body=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Aurea TV//Sports//ES','CALSCALE:GREGORIAN','BEGIN:VEVENT','UID:'+clean(id)+'@aurea-tv','DTSTAMP:'+utc(Date.now()),'DTSTART:'+utc(x.start),'DTEND:'+utc(x.end),'SUMMARY:'+clean(x.title),'DESCRIPTION:'+clean(x.sub+' · '+x.channels.join(', ')),'END:VEVENT','END:VCALENDAR'].join('\r\n');const blob=new Blob([body],{type:'text/calendar;charset=utf-8'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='aurea-'+id.replace(/[^a-z0-9-]/gi,'-')+'.ics';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1200)}
 function addMosaic(id){const m=arr(matches).find(x=>String(x.idx)===String(id));if(!m)return false;if(typeof act5==='function'&&typeof matchKey5==='function'){const key=matchKey5(m);act5('six:'+key,has5('six',key)?'✓ En mosaico':'+ Mosaico');return true}document.querySelector('[data-five="studio"]')?.click();return false}
 function setTeam(which,value){if(which==='a')compareA=value;else compareB=value;active='compare';mount()}
 return {mount,select,toggleSpoilers,exportEvent,addMosaic,setTeam};
})();
const __aureaSportsBaseRender=__aureaSportsCenterV2.render;
__aureaSportsCenterV2.render=function(){__aureaSportsBaseRender();__aureaSportsExperience.mount()};
document.addEventListener('click',e=>{
 const tab=e.target.closest('#spx-board [data-spx-tab]');if(tab){e.preventDefault();e.stopPropagation();__aureaSportsExperience.select(tab.dataset.spxTab);return}
 const toggle=e.target.closest('#spx-board [data-spx-spoilers]');if(toggle){e.preventDefault();e.stopPropagation();__aureaSportsExperience.toggleSpoilers();return}
 const exportButton=e.target.closest('#spx-board [data-spx-export]');if(exportButton){e.preventDefault();e.stopPropagation();__aureaSportsExperience.exportEvent(exportButton.dataset.spxExport);return}
 const mosaic=e.target.closest('#spx-board [data-spx-mosaic]');if(mosaic){e.preventDefault();e.stopPropagation();const ok=__aureaSportsExperience.addMosaic(mosaic.dataset.spxMosaic);mosaic.textContent=ok?'✓ Enviado al mosaico':'Abrir Áurea Studio ↗';return}
},true);
document.addEventListener('change',e=>{const s=e.target.closest('#spx-board [data-spx-team]');if(!s)return;__aureaSportsExperience.setTeam(s.dataset.spxTeam,s.value)});
"""
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--package",type=Path,required=True)
 a=p.parse_args()
 web=a.package/"dist"
 index,js_path,sw_path=(web/n for n in ("index.html","plus.js","sw.js"))
 for f in (index,js_path,sw_path):
  if not f.is_file():raise FileNotFoundError(f)
 html=index.read_text(encoding="utf-8");js=js_path.read_text(encoding="utf-8");sw=sw_path.read_text(encoding="utf-8")
 css=Path(__file__).with_name("sports-experience.css").read_text(encoding="utf-8")
 css_path=web/"sports-experience.css"
 changed=not css_path.is_file() or css_path.read_text(encoding="utf-8")!=css
 css_path.write_text(css,encoding="utf-8")
 link='<link rel="stylesheet" href="./sports-experience.css?v=1">'
 if link not in html:
  html=re.sub(r'<link rel="stylesheet" href="./sports-experience.css\?v=\d+">','',html)
  anchor='<link rel="stylesheet" href="./sports-center.css?v=2">'
  if html.count(anchor)!=1:raise RuntimeError("No se reconoce el enlace al centro deportivo")
  html=html.replace(anchor,anchor+link,1);index.write_text(html,encoding="utf-8")
 if MARKER not in js:
  js=js.rstrip()+"\n\n"+INJECTED.strip()+"\n";js_path.write_text(js,encoding="utf-8")
 cache=re.search(r"(const CACHE='aurea-shell-v)(\d+)(')",sw);assets=re.search(r"\bassets\s*=\s*\[",sw)
 if not cache or not assets:raise RuntimeError("No se reconoce la caché del Service Worker")
 if changed or "./sports-experience.css" not in sw:
  sw=sw[:cache.start(2)]+str(int(cache.group(2))+1)+sw[cache.end(2):]
  if "./sports-experience.css" not in sw:
   assets=re.search(r"\bassets\s*=\s*\[",sw);sw=sw[:assets.end()]+"'./sports-experience.css',"+sw[assets.end():]
  sw_path.write_text(sw,encoding="utf-8")
 print("Sports Experience instalado: jornada, radar, dónde verlo, calendario ICS, comparador, spoiler-free, multiview e inteligencia deportiva.")
if __name__=="__main__":main()

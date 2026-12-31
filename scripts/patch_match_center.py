#!/usr/bin/env python3
"""Install the redesigned match statistics, player portraits and tactical lineups."""
from __future__ import annotations
import argparse, re
from pathlib import Path

MARKER = "/* AUREA_MATCH_CENTER_V1 */"

INJECTED = r"""
/* AUREA_MATCH_CENTER_V1 */
const mcPhoto = p => {
 const a=p?.athlete||p||{}, h=a.headshot;
 const supplied=typeof h==='string'?h:(h?.href||h?.url||'');
 const id=String(a.id||'');
 const fallback=/^\d+$/.test(id)?'https://a.espncdn.com/i/headshots/soccer/players/full/'+id+'.png':'';
 const src=supplied||fallback;
 return /^https:\/\/a\.espncdn\.com\//i.test(src)?src:'';
};
const mcName = p => p?.athlete?.displayName||p?.displayName||p?.athlete?.shortName||'Jugador';
const mcInitials = p => mcName(p).split(/\s+/).filter(Boolean).slice(0,2).map(x=>x[0]).join('').toUpperCase();
const mcAvatar = (p,large=false) => {
 const src=mcPhoto(p);
 return '<span class="mc-avatar '+(large?'large':'')+'"><i>'+esc(mcInitials(p))+'</i>'+(src?'<img class="mc-player-img" loading="lazy" decoding="async" referrerpolicy="no-referrer" alt="" src="'+attr(src)+'">':'')+'</span>';
};
const mcRole = p => p?.position?.displayName||p?.position?.name||p?.position?.abbreviation||'Posición sin confirmar';
const mcTeamForPlayer = (d,id) => (d.rosters||[]).find(t=>(t.roster||[]).some(p=>String(p.athlete?.id)===String(id)));
const mcPlayerStats = p => (p.stats||[]).filter(s=>s&&s.name).slice(0,12);
function mcPlayerDetail(p,team){
 const stat=mcPlayerStats(p),teamName=team?.team?.displayName||'Equipo';
 const values=stat.slice(0,6).map(s=>'<div class="mc-player-stat"><b>'+esc(statVal(s))+'</b><small>'+esc(labelStat(s))+'</small></div>').join('');
 return '<div class="mc-player-detail">'+mcAvatar(p,true)+'<div class="mc-player-copy"><span class="mc-overline">'+esc(teamName)+'</span><h3>'+esc(mcName(p))+'</h3><p>'+esc(mcRole(p))+(p.jersey?' · Dorsal '+esc(p.jersey):'')+'</p><span class="mc-player-status">'+(p.starter?'Titular':p.subbedIn?'Ha participado':p.subbedOut?'Sustituido':'Plantilla')+'</span></div></div>'+(values?'<div class="mc-player-stats">'+values+'</div>':'<p class="mc-muted">El proveedor no ha publicado estadísticas individuales para este jugador.</p>')+(stat.length>6?'<details class="mc-all-player-stats"><summary>Ver todas las estadísticas</summary>'+table([['Dato','Valor'],...stat.map(s=>[labelStat(s),statVal(s)])])+'</details>':'');
}
function mcPlayerCard(p,team,bench=false){
 const name=mcName(p),role=mcRole(p),marker=p.subbedOut?'↓':p.subbedIn?'↑':'';
 return '<button type="button" class="mc-player-card '+(bench?'bench':'')+'" data-ath="'+attr(String(p.athlete?.id||''))+'" aria-label="Ver ficha de '+attr(name)+'">'+mcAvatar(p)+'<span class="mc-player-identity"><b>'+esc(name)+'</b><small>'+esc(role)+'</small></span><span class="mc-shirt">'+esc(p.jersey||'—')+'</span>'+(marker?'<span class="mc-sub-marker">'+marker+'</span>':'')+'</button>';
}
function mcPlayerSpot(p){
 return '<button type="button" class="mc-pitch-player" data-ath="'+attr(String(p.athlete?.id||''))+'" aria-label="Ver ficha de '+attr(mcName(p))+'">'+mcAvatar(p)+'<b>'+esc(p.jersey||'—')+'</b><small>'+esc((p.athlete?.lastName||mcName(p).split(' ').slice(-1)[0]).slice(0,15))+'</small></button>';
}
function mcFormation(t,d){
 const fromBox=(d.boxscore?.form||[]).find(x=>String(x.team?.id)===String(t.team?.id))?.formationSummary;
 return String(t.formation||fromBox||'').trim();
}
function mcRoleKey(p){
 const s=mcRole(p).toLowerCase();
 if(/goalkeeper|keeper|portero|arquero/.test(s))return 'gk';
 if(/defen|back|lateral|central/.test(s))return 'def';
 if(/mid|medio|volante|interior/.test(s))return 'mid';
 if(/forward|striker|attack|delantero|extremo|punta/.test(s))return 'fwd';
 return 'unknown';
}
function mcTactical(t,d){
 const starters=(t.roster||[]).filter(p=>p.starter);
 const formation=mcFormation(t,d);
 const lines=formation.split('-').map(x=>Number(x));
 const validName=/^\d{1,2}(?:-\d{1,2}){2,3}$/.test(formation)&&lines.every(n=>n>=1&&n<=5)&&lines.reduce((a,b)=>a+b,0)===10;
 if(starters.length!==11)return '<div class="mc-no-formation"><b>Once inicial incompleto</b><span>La fuente no ha confirmado los once titulares. Se muestra la plantilla disponible sin dibujar una formación aproximada.</span></div>';
 if(!validName)return '<div class="mc-no-formation"><b>Formación pendiente de publicación</b><span>Los titulares están disponibles, pero el proveedor no ha confirmado un sistema táctico válido. No mostramos una formación inventada.</span></div>';
 let rows=null;
 const places=starters.map(p=>Number(p.formationPlace));
 if(places.every(Number.isFinite)&&new Set(places).size===11){
  const sorted=[...starters].sort((a,b)=>Number(a.formationPlace)-Number(b.formationPlace));
  const sizes=[1,...lines];let at=0;rows=sizes.map(n=>{const r=sorted.slice(at,at+n);at+=n;return r});
 }else{
  const buckets={gk:[],def:[],mid:[],fwd:[]};
  starters.forEach(p=>{const k=mcRoleKey(p);if(buckets[k])buckets[k].push(p)});
  const expected=[1,lines[0],lines.slice(1,-1).reduce((a,b)=>a+b,0),lines.at(-1)];
  const actual=[buckets.gk.length,buckets.def.length,buckets.mid.length,buckets.fwd.length];
  // Only collapse midfield rows when the published system has a single midfield line.
  if(lines.length===3&&expected.every((n,i)=>n===actual[i]))rows=[buckets.gk,buckets.def,buckets.mid,buckets.fwd];
 }
 if(!rows)return '<div class="mc-no-formation"><b>'+esc(formation)+' · sistema publicado</b><span>La fuente ofrece el dibujo táctico, pero no una posición verificable para todos los titulares. Consulta las fichas individuales y el once confirmado.</span></div>';
 const visual=[...rows].reverse();
 return '<div class="mc-pitch-wrap"><div class="mc-pitch-head"><span>FORMACIÓN CONFIRMADA</span><b>'+esc(formation)+'</b></div><div class="mc-pitch"><i class="mc-pitch-mid"></i><i class="mc-pitch-circle"></i><i class="mc-pitch-box top"></i><i class="mc-pitch-box bottom"></i>'+visual.map((row,i)=>'<div class="mc-pitch-row row-'+row.length+'">'+row.map(mcPlayerSpot).join('')+'</div>').join('')+'<span class="mc-pitch-label top">ATAQUE</span><span class="mc-pitch-label bottom">PORTERÍA</span></div><small class="mc-pitch-note">Vista táctica construida con el sistema y las posiciones publicados por ESPN. Pulsa un futbolista para abrir su ficha.</small></div>';
}
lineups = function(d){
 const teams=homeFirst(d.rosters||[]),team=teams[Math.min(lineupSide,Math.max(0,teams.length-1))];
 if(!team)return empty('Alineaciones pendientes de confirmación.');
 const starters=(team.roster||[]).filter(p=>p.starter);
 const bench=(team.roster||[]).filter(p=>!p.starter);
 const sideTabs=teams.map((x,i)=>'<button class="'+(i===lineupSide?'on':'')+'" data-action="side'+i+'">'+esc(x.team.displayName)+'</button>').join('');
 return '<section class="mc-roster-section"><div class="mc-content-head"><div><span class="mc-overline">PLANTILLA DEL PARTIDO</span><h3>Jugadores convocados</h3><p>'+esc(team.team.displayName)+' · '+starters.length+' titulares · '+bench.length+' suplentes</p></div></div><div class="mc-team-switch">'+sideTabs+'</div><div class="mc-roster-columns"><section><div class="mc-roster-heading"><h4>Once inicial</h4><span>'+starters.length+'</span></div><div class="mc-roster-list">'+(starters.length?starters.map(p=>mcPlayerCard(p,team,false)).join(''):empty('Once inicial no confirmado.'))+'</div></section><section><div class="mc-roster-heading"><h4>Banquillo</h4><span>'+bench.length+'</span></div><div class="mc-roster-list">'+(bench.length?bench.map(p=>mcPlayerCard(p,team,true)).join(''):empty('No hay suplentes publicados.'))+'</div></section></div><div id="onePlayer" class="mc-player-detail-placeholder"><span>＋</span><b>Explora las fichas de los jugadores</b><small>Selecciona cualquier futbolista para consultar su foto, posición y estadísticas individuales.</small></div></section>';
};
pitch3 = function(d){
 const teams=homeFirst(d.rosters||[]),team=teams[Math.min(lineupSide,Math.max(0,teams.length-1))];
 if(!team)return empty('Alineaciones pendientes de confirmación.');
 return '<section class="mc-tactical-section"><div class="mc-content-head"><div><span class="mc-overline">ANÁLISIS TÁCTICO</span><h3>El once sobre el césped</h3><p>Formación y posiciones confirmadas del proveedor, sin estimaciones manuales.</p></div></div><div class="mc-team-switch">'+teams.map((x,i)=>'<button class="'+(i===lineupSide?'on':'')+'" data-action="side'+i+'">'+esc(x.team.displayName)+'</button>').join('')+'</div>'+mcTactical(team,d)+'<div id="onePlayer" class="mc-player-detail-placeholder"><span>＋</span><b>Selecciona un jugador</b><small>Consulta su retrato y sus estadísticas disponibles.</small></div></section>';
};
duel3 = function(d){
 const allPlayers=homeFirst(d.rosters||[]).flatMap(t=>(t.roster||[]).filter(p=>p.starter||p.subbedIn));
 if(allPlayers.length<2)return empty('No hay suficientes jugadores confirmados para compararlos.');
 playerA=Math.min(playerA,allPlayers.length-1);playerB=Math.min(playerB,allPlayers.length-1);
 const select=(index,selected)=>'<label class="mc-compare-picker"><span>JUGADOR '+(index+1)+'</span><select aria-label="Futbolista '+(index+1)+'" id="compare'+index+'">'+allPlayers.map((p,j)=>option(j,mcName(p),selected)).join('')+'</select></label>';
 const left=allPlayers[playerA],right=allPlayers[playerB];
 const playerCard=(p)=>'<div class="mc-compare-player">'+mcAvatar(p,true)+'<b>'+esc(mcName(p))+'</b><small>'+esc(mcRole(p))+(p.jersey?' · #'+esc(p.jersey):'')+'</small></div>';
 return '<div class="mc-compare-panel"><div class="mc-compare-selectors">'+select(0,playerA)+select(1,playerB)+'</div><div class="mc-compare-duel">'+playerCard(left)+'<span>VS</span>'+playerCard(right)+'</div>'+metrics4({boxscore:{teams:[left,right].map(p=>({statistics:p.stats||[]}))}})+'</div>';
};
metrics4 = function(d){
 const teams=homeFirst(d.boxscore?.teams),[a,b]=teams.map(t=>Object.fromEntries((t.statistics||[]).map(x=>[x.name,x])));
 if(!a||!b)return '<div class="mc-no-data"><span>◷</span><b>Estadísticas aún no disponibles</b><small>El proveedor publicará los datos cuando estén disponibles para este partido.</small></div>';
 const ratios={shotPct:['shotsOnTarget','totalShots'],passPct:['accuratePasses','totalPasses'],crossPct:['accurateCrosses','totalCrosses'],longballPct:['accurateLongBalls','totalLongBalls'],tacklePct:['effectiveTackles','totalTackles']};
 const numeric=(t,k)=>{let raw=statVal(t[k]),n=parseFloat(raw);if(ratios[k]){let [x,y]=ratios[k],i=parseFloat(statVal(t[x])),j=parseFloat(statVal(t[y]));if(j===0)return NaN;if(Number.isFinite(i)&&j>0)return i/j*100;if(n<=1&&!String(raw).includes('%'))return n*100}return n};
 const value=(n,k)=>Number.isFinite(n)?n.toLocaleString('es-ES',{maximumFractionDigits:k.includes('expected')?2:1})+(k.endsWith('Pct')?' %':''):'—';
 const keys=unique([...Object.keys(a),...Object.keys(b)]),extra=keys.filter(k=>!statGroups.some(g=>g[1].includes(k)));
 const groups=[...statGroups,['Otros',extra]].map(([label,list],i)=>({label,i,list:list.filter(k=>keys.includes(k))})).filter(x=>x.list.length);
 if(!groups.length)return '<div class="mc-no-data"><span>◷</span><b>Sin estadísticas publicadas</b><small>Este partido aún no tiene datos comparativos.</small></div>';
 if(section!==7&&statGroup!==-1&&!groups.some(g=>g.i===statGroup))statGroup=groups[0].i;
 const individual=section===7,index=individual?-1:statGroup;
 let html=individual?'':'<div class="filters4 mc-stat-filters">'+[...groups,{i:-1,label:'Todas'}].map(g=>'<button data-metric="'+g.i+'" class="'+(g.i===index?'chosen':'')+'">'+esc(g.label)+'</button>').join('')+'</div>';
 const used=new Set();
 for(const group of groups){
  if(index!==-1&&index!==group.i)continue;
  let body='';
  for(const k of group.list){
   if(used.has(k))continue;used.add(k);
   const l=numeric(a,k),r=numeric(b,k),total=l+r,w=total>0&&Number.isFinite(total)?Math.max(0,Math.min(100,l*100/total)):0;
   if(k==='possessionPct'&&Number.isFinite(l)&&Number.isFinite(r)){
    body+='<div class="mc-possession"><div class="mc-possession-values"><b>'+value(l,k)+'</b><span>Posesión</span><b>'+value(r,k)+'</b></div><div class="mc-possession-bar"><i style="width:'+w+'%"></i><i style="width:'+(100-w)+'%"></i></div></div>';continue;
   }
   const label=namesES[k]||labelStat(a[k]||b[k]);
   body+='<div class="mc-stat-row"><div class="mc-stat-values"><b>'+value(l,k)+'</b><span>'+esc(label)+'</span><b>'+value(r,k)+'</b></div><div class="mc-stat-track">'+(total>0?'<i style="width:'+w+'%"></i><i style="width:'+(100-w)+'%"></i>':'<i class="empty"></i>')+'</div></div>';
  }
  if(body)html+='<section class="mc-stat-group">'+(index===-1?'<h3>'+esc(group.label)+'</h3>':'')+body+'</section>';
 }
 return '<section class="mc-statistics"><div class="mc-content-head"><div><span class="mc-overline">COMPARATIVA DEL PARTIDO</span><h3>Los números del encuentro</h3><p>'+esc(teams[0]?.team?.displayName||'Local')+' <span>·</span> '+esc(teams[1]?.team?.displayName||'Visitante')+'</p></div></div>'+html+'</section>';
};
function mcMatchHeader(m,s){
 const [home,away]=String(s?.score||'').split(/\s*[–-]\s*/);
 const state=s?.state==='post'?'Finalizado':s?.state==='in'?(/HT|half time|descanso/i.test(s.clock||'')?'Descanso':'En directo'):'Próximo';
 const center=s?.score&&home!=null&&away!=null?'<div class="mc-score-pair"><b>'+esc(home)+'</b><i>–</i><b>'+esc(away)+'</b></div>':'<div class="mc-kickoff">'+esc(hm(m.start))+'</div>';
 return '<section class="mc-match-hero"><div class="mc-match-competition"><span>'+esc(m.league)+'</span><span>'+esc(labelDate(m.start))+' · '+esc(hm(m.start))+'</span></div><div class="mc-match-sides"><button class="mc-match-team" data-team4="'+attr(m.home)+'">'+crest(m.home)+'<b>'+esc(m.home)+'</b><small>LOCAL</small></button><div class="mc-match-center"><span class="mc-match-state '+(s?.state==='in'?'live':'')+'">'+(s?.state==='in'?'<i></i>':'')+state+'</span>'+center+'<small>'+(s?.clock&&s.state==='in'?esc(s.clock):s?.state==='post'?'RESULTADO':'HORA PENINSULAR')+'</small></div><button class="mc-match-team" data-team4="'+attr(m.away)+'">'+crest(m.away)+'<b>'+esc(m.away)+'</b><small>VISITANTE</small></button></div><div class="mc-match-utility"><span>ÁUREA MATCH CENTER</span><span>ESPN · '+esc(hm(currentGame.at))+'</span></div></section>';
}
drawGame = function(){
 if(!currentGame)return;
 const {d,s,m}=currentGame,g=d.gameInfo||{},v=g.venue,refs=g.officials||d.header?.competitions?.[0]?.officials||[];
 const menu=tabs4.find(x=>x[1].includes(section))||tabs4[0],old=panel.scrollTop;
 const content=[
  ()=>metrics4(d)+(statGroup===0?match6(d):''),
  ()=>lineups(d),
  ()=>moments4(d,false),
  ()=>moments4(d,true),
  ()=>historyOf(d),
  ()=>pitch3(d),
  ()=>shot3(d),
  ()=>duel3(d),
  ()=>mcLeagueTableWithZones(d),
  ()=>extras3(d),
  ()=>'<section class="mc-info-section"><div class="mc-content-head"><div><span class="mc-overline">DETALLES DEL ESCENARIO</span><h3>Información del partido</h3></div></div><div class="mc-info-grid"><div><small>Estadio</small><b>'+esc(v?.fullName||'Sin confirmar')+'</b></div><div><small>Ciudad</small><b>'+esc(v?.address?.city||'Sin confirmar')+'</b></div><div><small>Asistencia</small><b>'+esc(g.attendance??'Sin confirmar')+'</b></div><div><small>Árbitros</small><b>'+esc(refs.map(o=>o.displayName||o.fullName||o.athlete?.displayName||'').filter(Boolean).join(' · ')||'Sin confirmar')+'</b></div></div></section>'
 ][section]();
 $('stats').innerHTML=mcMatchHeader(m,s)
  +'<nav class="nav4 mc-main-nav" aria-label="Secciones del partido">'+tabs4.map((x,i)=>'<button data-section="'+x[1][0]+'" aria-pressed="'+(x===menu)+'">'+['Resumen','Alineaciones','En directo','Clasificación','Información'][i]+'</button>').join('')+'</nav>'
  +(menu[1].length>1?'<div class="sub4 mc-sub-nav">'+menu[1].map(i=>'<button data-section="'+i+'" aria-pressed="'+(i===section)+'">'+({0:'Estadísticas',6:'Disparos',9:'Más datos',5:'Formación',1:'Jugadores',7:'Comparar',2:'Incidencias',3:'Minuto a minuto',8:'Tabla',4:'Historial',10:'Estadio'}[i]||sub4[i])+'</button>').join('')+'</div>':'')
  +'<div class="numbers mc-content">'+content+'</div>'
  +'<footer class="mc-source-note">Datos deportivos proporcionados por ESPN · Actualizado '+esc(hm(currentGame.at))+' · Horario peninsular</footer>';
 if(window.aureaIsland&&s.score&&s.state==='in')$('stats').insertAdjacentHTML('beforeend',buttons(btn('island4',island4===s.id?'Finalizar actividad':'Seguir en la pantalla bloqueada')));
 if(island4===s.id&&window.aureaIsland)sendIsland4(s,m,s.state==='post');
 panel.scrollTop=old;
 const nav=$('stats').querySelector('.nav4'),active=nav?.querySelector('[aria-pressed=true]');
 if(nav&&active&&window.innerWidth<790)nav.scrollLeft=Math.max(0,active.offsetLeft-nav.offsetLeft-(nav.clientWidth-active.offsetWidth)/2);
};
document.addEventListener('click',e=>{
 const button=e.target.closest('#stats [data-ath]');
 if(!button||!currentGame)return;
 const player=(currentGame.d.rosters||[]).flatMap(t=>(t.roster||[]).map(p=>({p,t}))).find(x=>String(x.p.athlete?.id)===String(button.dataset.ath));
 if(!player)return;
 const target=$('onePlayer');if(target)target.innerHTML=mcPlayerDetail(player.p,player.t);
});
document.addEventListener('error',e=>{if(e.target?.matches?.('#stats .mc-player-img'))e.target.remove()},true);
"""
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument("--package",type=Path,required=True)
 args=parser.parse_args()
 web=args.package/"dist"
 index,js_path,sw_path=(web/n for n in ("index.html","signature.js","sw.js"))
 for path in (index,js_path,sw_path):
  if not path.is_file():raise FileNotFoundError(path)
 html=index.read_text(encoding="utf-8")
 js=js_path.read_text(encoding="utf-8")
 sw=sw_path.read_text(encoding="utf-8")
 css_source=Path(__file__).with_name("match-center.css").read_text(encoding="utf-8")
 css_path=web/"match-center.css"
 css_changed=not css_path.is_file() or css_path.read_text(encoding="utf-8")!=css_source
 css_path.write_text(css_source,encoding="utf-8")
 link='<link rel="stylesheet" href="./match-center.css?v=1">'
 if link not in html:
  html=re.sub(r'<link rel="stylesheet" href="./match-center.css\?v=\d+">','',html)
  anchor='<link rel="stylesheet" href="./sports-center.css?v=2">'
  if html.count(anchor)!=1:raise RuntimeError("No se reconoce el enlace al diseño de Deportes")
  html=html.replace(anchor,anchor+link,1)
  index.write_text(html,encoding="utf-8")
 if MARKER not in js:
  js=js.rstrip()+"\n\n"+INJECTED.strip()+"\n"
  js_path.write_text(js,encoding="utf-8")
 match=re.search(r"(const CACHE='aurea-shell-v)(\d+)(')",sw)
 assets=re.search(r"\bassets\s*=\s*\[",sw)
 if not match or not assets:raise RuntimeError("No se reconoce la caché del Service Worker")
 if css_changed or "./match-center.css" not in sw:
  version=int(match.group(2))+1
  sw=sw[:match.start(2)]+str(version)+sw[match.end(2):]
  if "./match-center.css" not in sw:
   assets=re.search(r"\bassets\s*=\s*\[",sw)
   sw=sw[:assets.end()]+"'./match-center.css',"+sw[assets.end():]
  sw_path.write_text(sw,encoding="utf-8")
 print("Match Center instalado: estadísticas, alineaciones reales, retratos ESPN, formación verificada y diseño móvil.")
if __name__=="__main__":
 main()

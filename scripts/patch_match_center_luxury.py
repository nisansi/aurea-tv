#!/usr/bin/env python3
"""Apply Áurea's luxury match-center treatment and remove Control Center if present."""
from __future__ import annotations
import argparse
import re
from pathlib import Path

MARKER = "/* AUREA_MATCH_CENTER_LUXURY_V1 */"
INJECTED = r"""
/* AUREA_MATCH_CENTER_LUXURY_V1 */
const mcSafeHex = value => {
 const raw=String(value||'').trim().replace(/^#/,'');
 if(/^[0-9a-f]{6}$/i.test(raw))return '#'+raw.toLowerCase();
 if(/^[0-9a-f]{3}$/i.test(raw))return '#'+raw.split('').map(x=>x+x).join('').toLowerCase();
 return '';
};
function mcTeamPalette(d,m){
 const header=(d?.header?.competitions||[]).flatMap(x=>x.competitors||[]);
 const box=d?.boxscore?.teams||[];
 const rosters=d?.rosters||[];
 const entries=[
  ...header.map(x=>({team:x.team||x,side:x.homeAway||''})),
  ...box.map(x=>({team:x.team||x,side:x.homeAway||''})),
  ...rosters.map(x=>({team:x.team||x,side:x.homeAway||''}))
 ];
 const normal=x=>String(x||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
 const pick=(side,name)=>entries.find(x=>normal(x.team?.displayName||x.team?.name||x.team?.shortDisplayName)===normal(name))||entries.find(x=>x.side===side);
 const color=(x,alternate=false)=>mcSafeHex(alternate?(x?.team?.alternateColor||x?.team?.alternate_color):(x?.team?.color||x?.team?.primaryColor||x?.team?.primary_color));
 const home=pick('home',m?.home),away=pick('away',m?.away);
 return {home:color(home)||'#c8a45f',away:color(away)||'#8b91c5',homeAlt:color(home,true)||'#f0d99b',awayAlt:color(away,true)||'#bdc4ed'};
}
function mcApplyTeamPalette(d,m){
 const p=mcTeamPalette(d,m),root=$('stats');
 if(!root)return;
 root.style.setProperty('--mc-home-color',p.home);
 root.style.setProperty('--mc-away-color',p.away);
 root.style.setProperty('--mc-home-alt',p.homeAlt);
 root.style.setProperty('--mc-away-alt',p.awayAlt);
}
function mcMatchHeader(m,s){
 const d=currentGame?.d;
 mcApplyTeamPalette(d,m);
 const [home,away]=String(s?.score||'').split(/\s*[–-]\s*/);
 const state=s?.state==='post'?'Finalizado':s?.state==='in'?(/HT|half time|descanso/i.test(s.clock||'')?'Descanso':'En directo'):'Próximo';
 const center=s?.score&&home!=null&&away!=null?'<div class="mc-score-pair"><b>'+esc(home)+'</b><i>–</i><b>'+esc(away)+'</b></div>':'<div class="mc-kickoff">'+esc(hm(m.start))+'</div>';
 return '<section class="mc-match-hero"><div class="mc-match-competition"><span>'+esc(m.league)+'</span><span>'+esc(labelDate(m.start))+' · '+esc(hm(m.start))+'</span></div><div class="mc-match-sides"><button class="mc-match-team" data-team4="'+attr(m.home)+'">'+crest(m.home)+'<b>'+esc(m.home)+'</b><small>LOCAL</small></button><div class="mc-match-center"><span class="mc-match-state '+(s?.state==='in'?'live':'')+'">'+(s?.state==='in'?'<i></i>':'')+state+'</span>'+center+'<small>'+(s?.clock&&s.state==='in'?esc(s.clock):s?.state==='post'?'RESULTADO':'HORA PENINSULAR')+'</small></div><button class="mc-match-team" data-team4="'+attr(m.away)+'">'+crest(m.away)+'<b>'+esc(m.away)+'</b><small>VISITANTE</small></button></div><div class="mc-match-utility"><span>ÁUREA MATCH CENTER</span><span>ESPN · '+esc(hm(currentGame.at))+'</span></div></section>';
}
function mcNormaliseControlLabel(value){
 return String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/\s+/g,' ').trim().toLowerCase();
}
function mcRemoveControlCenter(){
 const targets=[...document.querySelectorAll('#pages button,#pages a,[role="tab"],nav button,nav a')];
 for(const el of targets){
  const labels=[el.innerText,el.textContent,el.getAttribute('aria-label'),el.getAttribute('title'),el.getAttribute('data-label')].map(mcNormaliseControlLabel);
  if(labels.some(label=>label==='centro de control'||label==='control center'))el.remove();
 }
 const named=document.querySelectorAll('[id*="control-center" i],[class*="control-center" i],[data-page*="control-center" i],[id*="controlcenter" i],[class*="controlcenter" i],[data-page*="controlcenter" i],[id*="centro-control" i],[class*="centro-control" i],[data-page*="centro-control" i]');
 named.forEach(el=>{if(el!==document.body)el.remove()});
 for(const heading of document.querySelectorAll('h1,h2,h3,h4,[data-title]')){
  const labels=[heading.innerText,heading.textContent,heading.getAttribute('data-title')].map(mcNormaliseControlLabel);
  if(!labels.some(label=>label==='centro de control'||label==='control center'))continue;
  const section=heading.closest('section,article,[data-page],.page,.view')||heading.parentElement;
  if(section&&section!==document.body)section.remove();
 }
}
mcRemoveControlCenter();
const mcControlCenterObserver=new MutationObserver(()=>mcRemoveControlCenter());
if(document.documentElement)mcControlCenterObserver.observe(document.documentElement,{childList:true,subtree:true});

/* AUREA_TACTICAL_PITCH_V2 */
function mcPitchPlayerStats(p){
 const source=Array.isArray(p?.stats)?p.stats:[];
 const definitions=[
  {keys:['goals','totalGoals'],label:'G',name:'Goles'},
  {keys:['assists','totalAssists'],label:'A',name:'Asistencias'},
  {keys:['yellowCards','yellowCard'],label:'TA',name:'Tarjetas amarillas'},
  {keys:['redCards','redCard'],label:'TR',name:'Tarjetas rojas'}
 ];
 const found=[];
 for(const def of definitions){
  const stat=source.find(s=>def.keys.includes(String(s?.name||s?.abbreviation||s?.type||'')));
  if(!stat)continue;
  const raw=statVal(stat),num=Number(String(raw).replace(',','.'));
  if(!Number.isFinite(num)||num<=0)continue;
  found.push({label:def.label,name:def.name,value:raw});
 }
 return found;
}
mcPlayerSpot = function(p){
 const name=mcName(p),role=mcRole(p),shirt=p.jersey||'—',stats=mcPitchPlayerStats(p);
 const statText=stats.length?stats.map(x=>x.name+': '+x.value).join(', '):'Sin estadísticas individuales publicadas';
 const description=name+', dorsal '+shirt+', '+role+'. '+statText+'. Pulsa para abrir la ficha del jugador.';
 return '<button type="button" class="mc-pitch-player" data-ath="'+attr(String(p.athlete?.id||''))+'" aria-label="'+attr(description)+'" aria-pressed="false" title="'+attr(description)+'">'+mcAvatar(p)+'<span class="mc-pitch-player-number">'+esc(shirt)+'</span><b>'+esc(name)+'</b><small>'+esc(role)+'</small>'+(stats.length?'<span class="mc-pitch-statline" aria-label="'+attr(statText)+'">'+stats.map(x=>'<i title="'+attr(x.name)+'">'+esc(x.label)+' <b>'+esc(x.value)+'</b></i>').join('')+'</span>':'')+'</button>';
};
mcTactical = function(t,d){
 const starters=(t.roster||[]).filter(p=>p.starter);
 const formation=mcFormation(t,d);
 const lines=formation.split('-').map(x=>Number(x));
 const validName=/^\d{1,2}(?:-\d{1,2}){2,3}$/.test(formation)&&lines.every(n=>n>=1&&n<=5)&&lines.reduce((a,b)=>a+b,0)===10;
 if(starters.length!==11)return '<div class="mc-no-formation" role="status"><b>Once inicial incompleto</b><span>La fuente no ha confirmado los once titulares. Se muestra la plantilla disponible sin dibujar una formación aproximada.</span></div>';
 if(!validName)return '<div class="mc-no-formation" role="status"><b>Formación pendiente de publicación</b><span>Los titulares están disponibles, pero el proveedor no ha confirmado un sistema táctico válido. No mostramos una formación inventada.</span></div>';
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
  if(lines.length===3&&expected.every((n,i)=>n===actual[i]))rows=[buckets.gk,buckets.def,buckets.mid,buckets.fwd];
 }
 if(!rows)return '<div class="mc-no-formation" role="status"><b>'+esc(formation)+' · sistema publicado</b><span>La fuente ofrece el dibujo táctico, pero no una posición verificable para todos los titulares. Consulta las fichas individuales y el once confirmado.</span></div>';
 const visual=[...rows].reverse();
 const teamName=t.team?.displayName||'Equipo';
 const count=starters.length;
 return '<div class="mc-pitch-wrap mc-pitch-wrap-immersive"><div class="mc-pitch-head"><div><span>ONCE OFICIAL · '+esc(teamName)+'</span><small>'+count+' TITULARES CONFIRMADOS</small></div><b>'+esc(formation)+'</b></div><div class="mc-pitch" role="group" aria-label="Campo táctico de '+attr(teamName)+', formación '+attr(formation)+'. Once inicial confirmado. Cada jugador es un botón que abre su ficha."><i class="mc-pitch-mid" aria-hidden="true"></i><i class="mc-pitch-circle" aria-hidden="true"></i><i class="mc-pitch-box top" aria-hidden="true"></i><i class="mc-pitch-box bottom" aria-hidden="true"></i><i class="mc-pitch-goal top" aria-hidden="true"></i><i class="mc-pitch-goal bottom" aria-hidden="true"></i><i class="mc-pitch-arc top" aria-hidden="true"></i><i class="mc-pitch-arc bottom" aria-hidden="true"></i>'+visual.map((row,i)=>'<div class="mc-pitch-row row-'+row.length+'" role="group" aria-label="Línea '+(i+1)+'">'+row.map(mcPlayerSpot).join('')+'</div>').join('')+'<span class="mc-pitch-label top" aria-hidden="true">ATAQUE</span><span class="mc-pitch-label bottom" aria-hidden="true">PORTERÍA</span></div><div class="mc-pitch-legend"><span><i class="mc-legend-dot"></i> Titular confirmado</span><span>Selecciona un jugador para ver su ficha</span></div><small class="mc-pitch-note">Posiciones y sistema táctico publicados por ESPN. Los indicadores individuales solo aparecen cuando el proveedor facilita esos datos.</small></div>';
};
document.addEventListener('click',e=>{
 const button=e.target.closest('#stats .mc-pitch-player');
 if(!button)return;
 document.querySelectorAll('#stats .mc-pitch-player[aria-pressed="true"]').forEach(el=>{el.setAttribute('aria-pressed','false');el.classList.remove('selected')});
 button.setAttribute('aria-pressed','true');
 button.classList.add('selected');
});

"""

def apply(package: Path) -> dict[str, int]:
    web = package / "dist"
    js_path, css_path, html_path = (web / n for n in ("signature.js", "match-center.css", "index.html"))
    for path in (js_path, css_path, html_path):
        if not path.is_file():
            raise FileNotFoundError(path)
    js = js_path.read_text(encoding="utf-8")
    css = css_path.read_text(encoding="utf-8")
    html = html_path.read_text(encoding="utf-8")
    if MARKER not in css:
        raise RuntimeError("El CSS luxury no está presente en scripts/match-center.css")
    if MARKER not in js:
        if "function mcMatchHeader(m,s){" not in js:
            raise RuntimeError("No se encuentra mcMatchHeader(m,s) en signature.js")
        js = js.rstrip() + "\n\n" + INJECTED.strip() + "\n"
        old = '<span>Posesión</span>'
        new = '<span class="mc-possession-ring" style="--mc-possession:\'+w+\'%">Posesión</span>'
        if old not in js:
            raise RuntimeError("No se encuentra el indicador de posesión")
        js = js.replace(old, new, 1)
        js_path.write_text(js, encoding="utf-8")
        match = re.search(r"(match-center\.css\?v=)(\d+)", html)
        if match:
            html = html[:match.start(2)] + str(int(match.group(2)) + 1) + html[match.end(2):]
            html_path.write_text(html, encoding="utf-8")
    return {"luxury_marker": 1, "dynamic_team_palette": 1, "control_center_removal_rule": 1}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    result = apply(args.package)
    print("Match Center Luxury aplicado: colores dinámicos, estadísticas premium y retirada del Centro de control por etiqueta exacta.")
    print(", ".join(f"{key}={value}" for key, value in result.items()))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

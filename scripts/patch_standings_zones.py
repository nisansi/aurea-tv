#!/usr/bin/env python3
"""Install accessible, competition-aware color zones in football league tables."""
from __future__ import annotations
import argparse, re
from pathlib import Path

MARKER = "/* AUREA_STANDINGS_ZONES_V1 */"
INJECTED = r"""
/* AUREA_STANDINGS_ZONES_V1 */
(function installAureaStandingsZones(){
 if(window.__aureaStandingsZonesInstalled)return;
 window.__aureaStandingsZonesInstalled=true;
 const keys=['champion','ucl','ucl-qual','uel','conference','promotion','promotion-playoff','relegation-playoff','relegation'];
 const clean=x=>String(x||'').replace(/\s+/g,' ').trim();
 const inRange=(n,r)=>!!r&&n>=r[0]&&n<=r[1];
 const contextFor=table=>{
  const hints=[];
  try{if(typeof league==='string'&&league&&league!=='Todas')hints.push(league);}catch(_){}
  ['data-league','data-competition','aria-label','title'].forEach(k=>{if(table.getAttribute(k))hints.push(table.getAttribute(k));});
  for(let n=table.parentElement,d=0;n&&n!==document.body&&d<5;n=n.parentElement,d++)
   ['data-league','data-competition','aria-label','title'].forEach(k=>{if(n.getAttribute?.(k))hints.push(n.getAttribute(k));});
  [...document.querySelectorAll('h1,h2,h3,h4')].filter(h=>(h.compareDocumentPosition(table)&Node.DOCUMENT_POSITION_FOLLOWING)!==0).slice(-4).forEach(h=>hints.push(h.textContent));
  hints.push(document.title||'');
  return clean(hints.join(' '));
 };
 const configFor=(name,n)=>{
  const s=String(name||'').toLowerCase();
  if(/segunda|hypermotion|liga smartbank|segunda division|segunda división/.test(s))
   return {type:'promotion',champion:1,promotion:[1,2],promotionPlayoff:[3,6],relegation:[Math.max(1,n-3),n]};
  if(/efl championship|english championship|championship/.test(s))
   return {type:'promotion',champion:1,promotion:[1,2],promotionPlayoff:[3,6],relegation:[Math.max(1,n-2),n]};
  if(/ligue 1|francia/.test(s))
   return {type:'europe',ucl:[2,3],uclQual:[4,4],uel:[5,5],conference:[6,6],relegationPlayoff:[n-2,n-2],relegation:[n-1,n],note:true};
  if(/bundesliga|alemania/.test(s))
   return {type:'europe',ucl:[2,4],uel:[5,5],conference:[6,6],relegationPlayoff:[n-2,n-2],relegation:[n-1,n],note:true};
  if(/eredivisie|primeira liga|liga portugal|portugal|paises bajos|pa[ií]ses bajos/.test(s))
   return {type:'europe',ucl:[2,2],uclQual:[3,3],uel:[4,4],conference:[5,5],relegation:[n-1,n],note:true};
  if(/laliga|la liga|primera division|primera división|premier league|serie a|italia|inglaterra|spain/.test(s))
   return {type:'europe',ucl:[2,4],uel:[5,5],conference:[6,6],relegation:[n-2,n],note:true};
  if(n===22)return {type:'promotion',promotion:[1,2],promotionPlayoff:[3,6],relegation:[n-3,n]};
  if(n===24)return {type:'promotion',promotion:[1,2],promotionPlayoff:[3,6],relegation:[n-2,n]};
  if(n===20)return {type:'europe',ucl:[2,4],uel:[5,5],conference:[6,6],relegation:[n-2,n],note:true};
  if(n===18)return {type:'europe',ucl:[2,4],uel:[5,5],conference:[6,6],relegation:[n-1,n],note:true};
  return {type:'generic',relegation:[Math.max(1,n-2),n]};
 };
 const zoneFor=(rank,c)=>{
  if(rank===1)return {key:'champion',label:'LÍDER · 1.º',desc:'Primer puesto; será campeón si termina la liga en esta posición.'};
  if(c.type==='promotion'){
   if(inRange(rank,c.promotion))return {key:'promotion',label:'ASCENSO DIRECTO',desc:'Puesto de ascenso directo.'};
   if(inRange(rank,c.promotionPlayoff))return {key:'promotion-playoff',label:'PLAY-OFF ASCENSO',desc:'Puesto de promoción mediante play-off.'};
  }
  if(inRange(rank,c.ucl))return {key:'ucl',label:'CHAMPIONS',desc:'Clasificación para la UEFA Champions League.'};
  if(inRange(rank,c.uclQual))return {key:'ucl-qual',label:'PREVIA CHAMPIONS',desc:'Clasificación previa para la UEFA Champions League.'};
  if(inRange(rank,c.uel))return {key:'uel',label:'EUROPA LEAGUE',desc:'Clasificación para la UEFA Europa League.'};
  if(inRange(rank,c.conference))return {key:'conference',label:'CONFERENCE',desc:'Clasificación para la UEFA Conference League.'};
  if(inRange(rank,c.relegationPlayoff))return {key:'relegation-playoff',label:'PLAY-OFF DESCENSO',desc:'Puesto de play-off de descenso.'};
  if(inRange(rank,c.relegation))return {key:'relegation',label:'DESCENSO',desc:'Puesto de descenso.'};
  return null;
 };
 const names={champion:'Campeón / líder',ucl:'Champions League','ucl-qual':'Previa Champions',uel:'Europa League',conference:'Conference League',promotion:'Ascenso directo','promotion-playoff':'Play-off de ascenso','relegation-playoff':'Play-off de descenso',relegation:'Descenso'};
 const descriptions={champion:'1.º puesto (campeón al cierre)',ucl:'Plaza Champions League','ucl-qual':'Previa de Champions',uel:'Plaza Europa League',conference:'Plaza Conference League',promotion:'Ascenso directo','promotion-playoff':'Puestos de play-off', 'relegation-playoff':'Play-off por permanencia',relegation:'Puestos de descenso'};
 const cells=row=>[...row.querySelectorAll('th,td,[role="cell"]')];
 const rowsOf=table=>{const r=[...(table.tBodies||[])].flatMap(b=>[...b.rows]);return r.length?r:[...(table.rows||[])].filter(x=>cells(x).length>1);};
 const rankOf=(row,i)=>{const t=clean(row.getAttribute('data-rank')||cells(row)[0]?.textContent),m=t.match(/^(\d{1,2})(?:\s*[.)ºª-]|\s|$)/);return m?Number(m[1]):i+1;};
 const paint=table=>{
  if(!(table instanceof HTMLTableElement))return;
  const rows=rowsOf(table);if(rows.length<16)return;
  const context=contextFor(table),head=clean(table.querySelector('thead')?.textContent||'');
  if(!/clasific|standings|liga|league|equipo|team|pts|puntos|played|jugados/i.test(context+' '+head))return;
  const cs=rows.map(cells);if(cs.some(x=>x.length<2))return;
  const ranks=rows.map(rankOf);if(new Set(ranks).size<Math.min(12,rows.length))return;
  const sig=context+'|'+rows.map((r,i)=>ranks[i]+':'+clean(cs[i][1]?.textContent)).join('|');
  if(table.dataset.aureaZonesSignature===sig)return;
  table.dataset.aureaZonesSignature=sig;table.classList.add('aurea-standings-table');
  table.setAttribute('aria-label','Clasificación con zonas de competición');
  const cfg=configFor(context,rows.length),used=new Set();
  rows.forEach((row,i)=>{
   keys.forEach(k=>row.classList.remove('aurea-zone--'+k));
   row.querySelectorAll('.aurea-zone-tag').forEach(t=>t.remove());delete row.dataset.aureaZone;
   const z=zoneFor(ranks[i],cfg);if(!z)return;
   used.add(z.key);row.classList.add('aurea-zone--'+z.key);row.dataset.aureaZone=z.key;
   row.setAttribute('aria-label',clean(row.textContent)+'. '+z.desc);
   const target=cs[i].slice(1).find(cell=>cell.querySelector('a')||/team|club|name|equipo/i.test(String(cell.className)))||cs[i][1];
   const badge=document.createElement('span');badge.className='aurea-zone-tag aurea-zone-tag--'+z.key;
   badge.textContent=z.label;badge.title=z.desc;badge.setAttribute('aria-label',z.desc);target.appendChild(badge);
  });
  const order=keys.filter(k=>used.has(k));
  let legend=table.previousElementSibling;
  if(!legend?.classList.contains('aurea-standings-legend')){
   legend=document.createElement('section');legend.className='aurea-standings-legend';
   legend.setAttribute('role','region');legend.setAttribute('aria-label','Leyenda de clasificación');
   table.parentNode.insertBefore(legend,table);
  }
  legend.innerHTML='<div class="aurea-standings-legend__head"><b>Zonas de clasificación</b><span>Los colores identifican el destino de cada puesto</span></div><div class="aurea-standings-legend__items">'+order.map(k=>'<span class="aurea-zone-key aurea-zone-key--'+k+'"><i aria-hidden="true"></i><b>'+names[k]+'</b><small>'+descriptions[k]+'</small></span>').join('')+'</div>'+(cfg.note?'<p>Las plazas europeas definitivas pueden variar por cupos adicionales UEFA y campeones de copa.</p>':'');
 };
 let pending=false;
 const schedule=()=>{if(pending)return;pending=true;const run=()=>{pending=false;document.querySelectorAll('table').forEach(paint);};if(window.requestAnimationFrame)window.requestAnimationFrame(run);else window.setTimeout(run,0);};
 const start=()=>{schedule();if(!document.body||!window.MutationObserver)return;new MutationObserver(schedule).observe(document.body,{childList:true,subtree:true,characterData:true});};
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})();
"""

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--package",type=Path,required=True)
    args=parser.parse_args()
    web=args.package/"dist"
    index,js_path,sw_path=(web/n for n in ("index.html","plus.js","sw.js"))
    for path in (index,js_path,sw_path):
        if not path.is_file(): raise FileNotFoundError(path)
    html=index.read_text(encoding="utf-8")
    js=js_path.read_text(encoding="utf-8")
    sw=sw_path.read_text(encoding="utf-8")
    css=Path(__file__).with_name("standings-zones.css").read_text(encoding="utf-8")
    css_path=web/"standings-zones.css"
    changed=not css_path.is_file() or css_path.read_text(encoding="utf-8")!=css
    css_path.write_text(css,encoding="utf-8")
    link=re.search(r'<link rel="stylesheet" href="./standings-zones\.css\?v=(\d+)">',html)
    if changed or not link:
        version=int(link.group(1))+1 if link else 1
        html=re.sub(r'<link rel="stylesheet" href="./standings-zones\.css\?v=\d+">',"",html)
        tag=f'<link rel="stylesheet" href="./standings-zones.css?v={version}">'
        anchor='<link rel="stylesheet" href="./sports-center.css?v=2">'
        if anchor in html: html=html.replace(anchor,anchor+tag,1)
        elif "</head>" in html: html=html.replace("</head>",tag+"</head>",1)
        else: raise RuntimeError("No se reconoce el punto de inserción del CSS")
        index.write_text(html,encoding="utf-8")
    if MARKER not in js:
        js=js.rstrip()+"\n\n"+INJECTED.strip()+"\n"
        js_path.write_text(js,encoding="utf-8")
    cache=re.search(r"(const CACHE='aurea-shell-v)(\d+)(')",sw)
    assets=re.search(r"\bassets\s*=\s*\[",sw)
    if not cache or not assets: raise RuntimeError("No se reconoce la caché del Service Worker")
    has_asset="./standings-zones.css" in sw
    if changed or not has_asset:
        version=int(cache.group(2))+1
        sw=sw[:cache.start(2)]+str(version)+sw[cache.end(2):]
        if not has_asset:
            assets=re.search(r"\bassets\s*=\s*\[",sw)
            sw=sw[:assets.end()]+"'./standings-zones.css',"+sw[assets.end():]
        sw_path.write_text(sw,encoding="utf-8")
    print("Zonas de clasificación instaladas: líder/campeón, Europa, ascenso y descenso.")

if __name__=="__main__":
    main()

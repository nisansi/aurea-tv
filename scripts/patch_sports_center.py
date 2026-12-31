#!/usr/bin/env python3
"""Install the editorial Sports Center layer in Áurea's generated web package."""
from __future__ import annotations
import argparse,re
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);a=p.parse_args();web=a.package/'dist'
 index,js,swp=(web/x for x in ('index.html','plus.js','sw.js'))
 for f in (index,js,swp):
  if not f.is_file():raise FileNotFoundError(f)
 html=index.read_text(encoding='utf-8');source=js.read_text(encoding='utf-8');sw=swp.read_text(encoding='utf-8')
 css_source=Path(__file__).with_name('sports-center.css').read_text(encoding='utf-8');css=web/'sports-center.css';changed=not css.is_file() or css.read_text(encoding='utf-8')!=css_source;css.write_text(css_source,encoding='utf-8')
 link='<link rel="stylesheet" href="./sports-center.css?v=1">'
 if link not in html:
  anchor='<link rel="stylesheet" href="./design-system.css?v=5">'
  if html.count(anchor)!=1:raise RuntimeError('No se reconoce el enlace al Design System')
  html=html.replace(anchor,anchor+link,1);index.write_text(html,encoding='utf-8')
 marker='/* AUREA_SPORTS_CENTER_V1 */'
 if marker not in source:
  wrapper=r'''/* AUREA_SPORTS_CENTER_V1 */
const __aureaSportsPageBase=sportsPage;
sportsPage=function(){
 __aureaSportsPageBase();
 const root=$('football');if(!root||root.querySelector('.sportsIntro'))return;
 const cards=[...root.querySelectorAll('#games > article.match, #games.tiles > .tile')];
 const direct=cards.filter(x=>x.querySelector('.live')).length;
 const followed=cards.filter(x=>x.querySelector('.side button[aria-pressed="true"]')).length;
 const matchCard=cards.find(x=>x.matches('article.match'));
 let featured='';
 if(matchCard){const idx=Number(matchCard.querySelector('[data-game]')?.dataset.game);const m=matches[idx];if(m)featured='<section class="sportsFeatured"><div><div class="sportsEyebrow">Encuentro destacado · '+esc(m.league)+'</div><h3>'+esc(m.home)+' <span>vs.</span> '+esc(m.away)+'</h3><p>'+esc(labelDate(m.start))+' · '+hm(m.start)+' · '+esc(m.channels.join(' · '))+'</p></div><button data-game="'+idx+'">Ver encuentro ↗</button></section>'}
 root.insertAdjacentHTML('afterbegin','<section class="sportsIntro"><div class="sportsEyebrow">Áurea · Deportes</div><h2>El deporte, en primera fila.</h2><p>Partidos, competiciones y emisiones deportivas reunidos en un solo lugar. Sigue tus equipos y consulta la programación disponible.</p></section><div class="sportsPulse" aria-live="polite"><div class="sportsMetric"><i>◷</i><div><b>'+cards.length+'</b><small>Eventos en agenda</small></div></div><div class="sportsMetric"><i>●</i><div><b>'+direct+'</b><small>En directo</small></div></div><div class="sportsMetric"><i>☆</i><div><b>'+followed+'</b><small>De tus equipos</small></div></div></div>'+featured);
 const pitch=$('pitch');if(pitch){const table=pitch.querySelector('[data-table]')?.outerHTML||'';pitch.innerHTML='<div class="sportsSectionHead"><div><h2>'+(sport==='Fútbol'?'Agenda de partidos':'Programación de '+esc(sport))+'</h2><p>'+cards.length+' '+(cards.length===1?'evento disponible':'eventos disponibles')+' · Horario peninsular</p></div>'+table+'</div>'}
};'''
  source+='\n'+wrapper+'\n';js.write_text(source,encoding='utf-8')
 m=re.search(r"(const CACHE='aurea-shell-v)(\d+)(')",sw);assets=re.search(r'\bassets\s*=\s*\[',sw)
 if not m or not assets:raise RuntimeError('No se reconoce la caché del Service Worker')
 if changed or './sports-center.css' not in sw:
  sw=sw[:m.start(2)]+str(int(m.group(2))+1)+sw[m.end(2):]
  if './sports-center.css' not in sw:
   assets=re.search(r'\bassets\s*=\s*\[',sw);sw=sw[:assets.end()]+"'./sports-center.css',"+sw[assets.end():]
  swp.write_text(sw,encoding='utf-8')
 print('Centro deportivo premium aplicado: cabecera editorial, métricas de agenda, encuentro destacado y tarjetas responsive.')
if __name__=='__main__':main()

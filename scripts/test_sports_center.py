#!/usr/bin/env python3
from __future__ import annotations
import argparse,re
from pathlib import Path

def validate(package:Path)->dict[str,int]:
 web=package/'dist';html=(web/'index.html').read_text(encoding='utf-8');js=(web/'plus.js').read_text(encoding='utf-8');css=(web/'sports-center.css').read_text(encoding='utf-8');sw=(web/'sw.js').read_text(encoding='utf-8')
 assert './sports-center.css?v=1' in html,'Falta enlace al CSS deportivo'
 for x in ('AUREA_SPORTS_CENTER_V1','sportsIntro','sportsPulse','sportsMetric','sportsFeatured','sportsSectionHead','Eventos en agenda','En directo','De tus equipos','data-game='):
  assert x in js,f'Falta componente o acción: {x}'
 for x in ('#football .sportsIntro','#football .sportsPulse','#football .sportsFeatured','#football .sportsMetric','#football #games .match','@media(max-width:790px)','prefers-reduced-motion:reduce'):
  assert x in css,f'Falta regla visual: {x}'
 assert './sports-center.css' in sw,'CSS deportivo no está en precache'
 m=re.search(r"const CACHE='aurea-shell-v(\d+)'",sw);assert m,'Caché no reconocida'
 assert 'matches[idx]' in js and 'labelDate(m.start)' in js,'El destacado debe usar datos reales del encuentro'
 return {'sports_center_checks':20,'cache_version':int(m.group(1))}
def main():
 p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);a=p.parse_args();print('Centro deportivo validado: '+', '.join(f'{k}={v}' for k,v in validate(a.package).items()))
if __name__=='__main__':main()

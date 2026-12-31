#!/usr/bin/env python3
"""Regression checks for Áurea's personal sports tools."""
from __future__ import annotations
import argparse,re
from pathlib import Path
def validate(package:Path)->dict[str,int]:
 web=package/'dist';html=(web/'index.html').read_text(encoding='utf-8');js=(web/'plus.js').read_text(encoding='utf-8');css=(web/'sports-experience.css').read_text(encoding='utf-8');sw=(web/'sw.js').read_text(encoding='utf-8')
 assert './sports-experience.css?v=1' in html,'Falta la hoja de experiencia deportiva'
 assert 'AUREA_SPORTS_EXPERIENCE_V1' in js,'No se instaló Sports Experience'
 required_js=('journey','myTeams','radar','watch','calendar','compare','intelligence','mosaic','data-spx-export','text/calendar','aurea-sport-spoilers','document.body.classList.toggle(\\'spx-spoiler-mode\\',spoilers)','Solo resultados finales publicados','No genera pronósticos')
 required_css=('#football .spx-board','#football .spx-entry','#football .spx-two','#football .spx-watch','#football .spx-days','#football .spx-records','#football .spx-followed','#football .spx-summary','#football .spx-mosaic','@media(max-width:790px)','prefers-reduced-motion:reduce')
 for x in required_js:assert x in js,'Falta herramienta o protección: '+x
 for x in required_css:assert x in css,'Falta estilo o adaptación: '+x
 assert './sports-experience.css' in sw,'CSS deportivo ausente de caché offline'
 m=re.search(r"const CACHE='aurea-shell-v(\d+)'",sw);assert m,'Caché no reconocida'
 return {'sports_experience_checks':len(required_js)+len(required_css)+3,'cache_version':int(m.group(1))}
def main():
 p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);a=p.parse_args()
 print('Sports Experience validado: '+', '.join(f'{k}={v}' for k,v in validate(a.package).items()))
if __name__=='__main__':main()

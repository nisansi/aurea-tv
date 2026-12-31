#!/usr/bin/env python3
"""Static regression tests for Áurea's redesigned football match detail."""
from __future__ import annotations
import argparse,re
from pathlib import Path

def validate(package:Path)->dict[str,int]:
 web=package/'dist'
 html=(web/'index.html').read_text(encoding='utf-8')
 js=(web/'signature.js').read_text(encoding='utf-8')
 css=(web/'match-center.css').read_text(encoding='utf-8')
 sw=(web/'sw.js').read_text(encoding='utf-8')
 assert './match-center.css?v=1' in html,'Falta el CSS del Match Center'
 assert 'AUREA_MATCH_CENTER_V1' in js,'Falta el rediseño de estadísticas'
 for needle in ('drawGame = function()','lineups = function(d)','pitch3 = function(d)','metrics4 = function(d)','headshot','formationPlace','mcTactical','mcPlayerDetail','mcLeagueTableWithZones(d)','data-ath=','data-section='):
  assert needle in js,f'Falta lógica de partido: {needle}'
 assert '[1,4,4,2]' not in js[js.index('AUREA_MATCH_CENTER_V1'):],'No se permite inventar una formación de reserva'
 for needle in ('#stats .mc-match-hero','#stats .mc-score-pair','#stats .mc-stat-group','#stats .mc-pitch','#stats .mc-player-card','#stats .mc-player-detail','#stats .mc-roster-columns','#stats .mc-compare-duel','@media(max-width:790px)','@media(max-width:390px)'):
  assert needle in css,f'Falta regla visual o móvil: {needle}'
 assert './match-center.css' in sw,'El CSS nuevo no está precargado en modo offline'
 m=re.search(r"const CACHE='aurea-shell-v(\d+)'",sw);assert m,'Caché PWA no reconocida'
 return {'match_center_checks':24,'cache_version':int(m.group(1))}
def main():
 p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);a=p.parse_args()
 print('Match Center validado: '+', '.join(f'{k}={v}' for k,v in validate(a.package).items()))
if __name__=='__main__':main()

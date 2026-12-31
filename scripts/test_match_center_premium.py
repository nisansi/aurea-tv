#!/usr/bin/env python3
"""Regression checks for the premium match-center experience."""
from __future__ import annotations
import argparse
from pathlib import Path
def validate(package:Path)->dict[str,int]:
 web=package/'dist'
 js=(web/'signature.js').read_text(encoding='utf-8')
 css=(web/'match-center.css').read_text(encoding='utf-8')
 assert 'AUREA_MATCH_CENTER_STADIUM_V1' in js,'Falta el modo estadio'
 for needle in ('__aureaDrawGameBase','data-mc-stadium','data-mc-timeline','mc-live-strip','mc-stadium-mode'):
  assert needle in js,f'Falta la función de estadio: {needle}'
 for needle in ('#stats .mc-live-strip','#stats.mc-stadium-mode .mc-match-hero','#stats .mc-stat-track i','#stats .mc-possession-bar','#stats .mc-player-card','@keyframes mc-bar-grow','@keyframes mc-enter','prefers-reduced-motion:reduce','@media(max-width:390px)'):
  assert needle in css,f'Falta el rediseño visual: {needle}'
 return {'stadium_checks':5,'premium_visual_checks':9}
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--package',type=Path,required=True)
 a=p.parse_args()
 print('Match Center Premium validado: '+', '.join(f'{k}={v}' for k,v in validate(a.package).items()))
if __name__=='__main__':main()

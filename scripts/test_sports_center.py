#!/usr/bin/env python3
"""Regression checks for the full Áurea Sports Center implementation."""
from __future__ import annotations
import argparse,re
from pathlib import Path

def validate(package:Path)->dict[str,int]:
 web=package/'dist'
 html=(web/'index.html').read_text(encoding='utf-8')
 js=(web/'plus.js').read_text(encoding='utf-8')
 css=(web/'sports-center.css').read_text(encoding='utf-8')
 sw=(web/'sw.js').read_text(encoding='utf-8')
 assert './sports-center.css?v=2' in html,'Falta la versión actual del CSS deportivo'
 assert 'AUREA_SPORTS_CENTER_V2_FULL_REBUILD' in js,'No se instaló el reemplazo integral del centro deportivo'
 assert 'sportsPage = () => __aureaSportsCenterV2.render()' in js,'La nueva página no sustituye sportsPage'
 required_js=('spro-hero','spro-stats','spro-sport-grid','spro-feature-grid','spro-live-panel','spro-agenda-section','spro-match-grid','spro-event-list','spro-bottom-grid','sportsSearch','data-sx="sport"','data-sx="day"','data-game=','data-prog=','data-star=','data-table=','data-five="radar"','No añadimos horarios inventados')
 required_league_js=('Serie A','Bundesliga','Ligue 1','ita.1','ger.1','fra.1','site.api.espn.com/apis/site/v2/sports/soccer/','externalFixtureCard','externalFeatureMatch','externalVisible','Promise.allSettled','externalChannelNames','Sin emisión identificada en la guía','channelsMarkup','ESPN')
 for item in required_league_js: assert item in js,f'Falta integración de competición europea: {item}'
 required_api_fixture_js=('external-fixtures.json','API-Football','sameExternalTeam','Calendario API-Football','espnEventId','externalFixtures.sort((a,b)=>a.start-b.start)','external-broadcasts.json','broadcastChannels','broadcastServices','externalBroadcastMarkup','externalBroadcastText','madridDate','sameBroadcastTeams','broadcastDateOnlyMatches','broadcastDateOnlyUnmatched','madridDate(candidate.start)===itemDate','daznAppLeagues','hasDaznLinear','broadcastServices.includes',' · APP')
 for item in required_api_fixture_js: assert item in js,f'Falta la fuente alternativa API-Football: {item}'
 assert "'colonia':'koln'" in js and "'cologne':'koln'" in js,'Falta equivalencia Colonia/Köln en el calendario Movistar'
 required_broadcast_aliases=('externalBroadcastAliases','internazionale milano','inter milan','bayern munich','paris saint germain','manchester utd','athletic bilbao','atletico madrid','brighton hove albion','olympique lyonnais','stade brestois','brestois','rennais','tottenham','newcastle united','racing club de lens','strasbourg alsace','hellas verona','como 1907','words.has(name)','overlapsKickoff','start>=kickoff-180*60*1000','end>=kickoff-10*60*1000','matches.filter(item=>','overlapsKickoff(item)')
 for item in required_broadcast_aliases: assert item in js,f'Falta equivalencia de emisión o control horario: {item}'
 for item in required_js: assert item in js,f'Falta funcionalidad o sección: {item}'
 required_css=('#football .spro-hero','#football .spro-stats','#football .spro-sport-grid','#football .spro-feature-grid','#football .spro-live-panel','#football .spro-agenda-section','#football .spro-match-grid','#football .spro-event-list','#football .spro-bottom-grid','@media(max-width:790px)','@media(min-width:1200px)','prefers-reduced-motion:reduce')
 required_league_css=('#football .spro-external-team','#football .spro-external-match .spro-card-actions a','#football .spro-live-row[href]','#football .spro-broadcast-link','#football .spro-broadcast-label','#football .spro-broadcast-external','#football .spro-broadcast-streaming')
 for item in required_league_css: assert item in css,f'Falta estilo de los nuevos partidos: {item}'
 for item in required_css: assert item in css,f'Falta estilo o breakpoint: {item}'
 assert './sports-center.css' in sw,'El CSS deportivo no está incluido en la caché offline'
 match=re.search(r"const CACHE='aurea-shell-v(\d+)'",sw);assert match,'No se reconoce la versión de caché'
 assert 'matches.filter(matchVisible)' in js and 'events.filter(p=>programSport(p,sport)' in js,'Las listas deben derivarse del EPG/calendario real'
 assert 'matchDetail' not in js[js.index('AUREA_SPORTS_CENTER_V2_FULL_REBUILD'):],'El nuevo módulo no debe mantener una copia del módulo anterior'
 return {'full_rebuild_checks':len(required_js)+len(required_css)+7,'cache_version':int(match.group(1))}
def main():
 p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);a=p.parse_args()
 print('Centro deportivo V2 validado: '+', '.join(f'{k}={v}' for k,v in validate(a.package).items()))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Install the browser-side API-Football lineup adapter without exposing keys."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

MARKER = "/* AUREA_API_FOOTBALL_LINEUPS_V1 */"

INJECTED = r"""
/* AUREA_API_FOOTBALL_LINEUPS_V1 */
(() => {
 const mcApiLineupsState = {loaded:false, loading:null, data:{matches:[]}};
 const mcApiLoadLineups = () => {
  if(mcApiLineupsState.loaded)return Promise.resolve(mcApiLineupsState.data);
  if(mcApiLineupsState.loading)return mcApiLineupsState.loading;
  mcApiLineupsState.loading=fetch('./lineups.json?refresh='+Date.now(),{cache:'no-store',credentials:'same-origin'})
   .then(response=>response.ok?response.json():null)
   .then(data=>{
    mcApiLineupsState.data=data&&Array.isArray(data.matches)?data:{matches:[]};
    return mcApiLineupsState.data;
   })
   .catch(()=>({matches:[]}))
   .then(data=>{mcApiLineupsState.loaded=true;mcApiLineupsState.data=data;return data;});
  return mcApiLineupsState.loading;
 };
 const mcApiNormalizeTeam = value => {
  let name=String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
   .replace(/&/g,' and ').replace(/[^a-z0-9]+/g,' ').trim()
   .replace(/\b(football club|soccer club|fc|cf|afc|ac|sc|club|the)\b/g,' ')
   .replace(/\b(de|del|la|los|las)\b/g,' ')
   .replace(/\s+/g,' ').trim();
  const aliases={
   'man utd':'manchester united','manchester utd':'manchester united','man united':'manchester united',
   'man city':'manchester city','inter milan':'inter','internazionale':'inter','ac milan':'milan',
   'paris saint germain':'psg','paris sg':'psg','bayern munchen':'bayern munich',
   'athletic bilbao':'athletic club','atletico madrid':'atletico madrid',
   'newcastle utd':'newcastle united','sporting lisbon':'sporting cp',
   'spurs':'tottenham hotspur','wolves':'wolverhampton wanderers'
  };
  return aliases[name]||name;
 };
 const mcApiSameTeam = (left,right) => {
  const a=mcApiNormalizeTeam(left),b=mcApiNormalizeTeam(right);
  if(!a||!b)return false;
  if(a===b||a.includes(b)||b.includes(a))return Math.min(a.length,b.length)>=5;
  const aa=a.split(' '),bb=b.split(' ');
  const overlap=aa.filter(token=>token.length>2&&bb.includes(token)).length;
  return overlap>=2&&overlap/Math.max(aa.length,bb.length)>=0.66;
 };
 const mcApiFindFixture = match => {
  if(!match||!Array.isArray(mcApiLineupsState.data.matches))return null;
  const start=Number(match.start||0);
  const candidates=mcApiLineupsState.data.matches.map(item=>{
   const fixture=item.fixture||{},teams=item.teams||{},home=teams.home||{},away=teams.away||{};
   const kickoff=Number(fixture.timestamp||0)*1000;
   const gap=Math.abs(kickoff-start);
   if(!start||!kickoff||gap>2*60*60*1000)return null;
   if(!mcApiSameTeam(match.home,home.name)||!mcApiSameTeam(match.away,away.name))return null;
   if(!Array.isArray(item.lineups)||!item.lineups.length)return null;
   return {item,gap};
  }).filter(Boolean).sort((a,b)=>a.gap-b.gap);
  return candidates[0]?.item||null;
 };
 const mcApiPosition = code => ({
  G:'Portero',D:'Defensa',M:'Centrocampista',F:'Delantero'
 }[String(code||'').toUpperCase()]||'Posición sin confirmar');
 const mcApiPlayer = (player,starter,index) => {
  const id=player.id;
  const grid=String(player.grid||'').match(/^(\d+):(\d+)$/);
  const formationPlace=grid?Number(grid[1])*100+Number(grid[2]):undefined;
  return {
   athlete:{
    id:id==null?'api-'+String(player.name||index):String(id),
    displayName:String(player.name||'Jugador'),
    shortName:String(player.name||'Jugador'),
    lastName:String(player.name||'').split(/\s+/).slice(-1)[0]||'',
    headshot:id!=null?'https://media.api-sports.io/football/players/'+encodeURIComponent(String(id))+'.png':''
   },
   jersey:player.number==null?'—':String(player.number),
   position:{displayName:mcApiPosition(player.pos)},
   formationPlace,
   starter:!!starter,
   stats:[]
  };
 };
 const mcApiBuildRosters = fixture => {
  const homeId=String(fixture.teams?.home?.id??'');
  const awayId=String(fixture.teams?.away?.id??'');
  return (fixture.lineups||[]).map(lineup=>{
   const team=lineup.team||{},teamId=String(team.id??'');
   const side=teamId===homeId?'home':teamId===awayId?'away':'';
   const starters=(lineup.startXI||[]).map((row,index)=>mcApiPlayer(row.player||row,true,index));
   const substitutes=(lineup.substitutes||[]).map((row,index)=>mcApiPlayer(row.player||row,false,index+starters.length));
   return {
    team:{id:team.id,displayName:team.name||'Equipo',shortDisplayName:team.name||'Equipo',logo:team.logo||''},
    homeAway:side,
    formation:lineup.formation||'',
    coach:lineup.coach||{},
    roster:[...starters,...substitutes]
   };
  }).filter(team=>team.roster.length);
 };
 const mcApiDataFor = data => mcApiFindFixture(currentGame?.m||{}) ? mcApiFindFixture(currentGame?.m||{}) : null;
 const mcOriginalLineupsApi = lineups;
 const mcOriginalPitchApi = pitch3;
 lineups = function(data) {
  const fixture=mcApiDataFor(data);
  if(!fixture)return mcOriginalLineupsApi(data);
  return mcOriginalLineupsApi({...data,rosters:mcApiBuildRosters(fixture)});
 };
 pitch3 = function(data) {
  const fixture=mcApiDataFor(data);
  if(!fixture)return mcOriginalPitchApi(data);
  return mcOriginalPitchApi({...data,rosters:mcApiBuildRosters(fixture)});
 };
 const mcOriginalDrawGameApi = drawGame;
 drawGame = function() {
  mcOriginalDrawGameApi();
  if(!mcApiLineupsState.loaded&&!mcApiLineupsState.loading) {
   mcApiLoadLineups().then(()=>{
    if(currentGame) {
     mcOriginalDrawGameApi();
     const note=document.querySelector('#stats .mc-source-note');
     if(note)note.textContent=mcApiDataFor(currentGame.d)?'Estadísticas generales: ESPN · Alineaciones y fotografías: API-Football':'Datos deportivos proporcionados por ESPN · Alineaciones alternativas cuando están disponibles';
    }
   });
  } else if(mcApiLineupsState.loaded) {
   const note=document.querySelector('#stats .mc-source-note');
   if(note&&currentGame)note.textContent=mcApiDataFor(currentGame.d)?'Estadísticas generales: ESPN · Alineaciones y fotografías: API-Football':'Datos deportivos proporcionados por ESPN · Alineaciones alternativas cuando están disponibles';
  }
 };
 document.addEventListener('click',event=>{
  const button=event.target.closest('#stats [data-ath]');
  if(!button||!currentGame)return;
  const fixture=mcApiDataFor(currentGame.d);
  if(!fixture)return;
  const roster=mcApiBuildRosters(fixture);
  const selected=roster.flatMap(team=>team.roster.map(player=>({player,team})))
   .find(item=>String(item.player.athlete.id)===String(button.dataset.ath));
  const target=document.querySelector('#stats #onePlayer');
  if(selected&&target)target.innerHTML=mcPlayerDetail(selected.player,selected.team);
 });
})();
"""

def apply(package: Path) -> dict[str, int]:
    web = package / "dist"
    js_path = web / "signature.js"
    sw_path = web / "sw.js"
    for path in (js_path, sw_path):
        if not path.is_file():
            raise FileNotFoundError(path)
    js = js_path.read_text(encoding="utf-8")
    sw = sw_path.read_text(encoding="utf-8")
    if "AUREA_MATCH_CENTER_V1" not in js or "drawGame = function()" not in js:
        raise RuntimeError("El Match Center base no está instalado; aplica antes patch_match_center.py")
    if MARKER not in js:
        photo_old = r"return /^https:\/\/a\.espncdn\.com\//i.test(src)?src:'';"
        photo_new = r"return /^https:\/\/(?:a\.espncdn\.com|media\.api-sports\.io)\//i.test(src)?src:'';"
        if photo_old not in js:
            raise RuntimeError("No se reconoce el validador de fotografías de mcPhoto")
        js = js.replace(photo_old, photo_new, 1)
        js = js.rstrip() + "\n\n" + INJECTED.strip() + "\n"
        js_path.write_text(js, encoding="utf-8")
        match = re.search(r"(const CACHE='aurea-shell-v)(\d+)(')", sw)
        if not match:
            raise RuntimeError("No se reconoce la versión de caché del Service Worker")
        version = int(match.group(2)) + 1
        sw = sw[:match.start(2)] + str(version) + sw[match.end(2):]
        sw_path.write_text(sw, encoding="utf-8")
    return {"api_lineups_marker": 1, "player_photo_domains": 2, "service_worker_cache_bump": 1}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    result = apply(args.package)
    print("Adaptador API-Football instalado: alineaciones oficiales, suplentes, formación y fotografías.")
    print(", ".join(f"{key}={value}" for key, value in result.items()))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

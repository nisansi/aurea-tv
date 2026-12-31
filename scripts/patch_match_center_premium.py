#!/usr/bin/env python3
"""Add the immersive stadium mode to Áurea's match detail."""
from __future__ import annotations
import argparse
from pathlib import Path

MARKER = "/* AUREA_MATCH_CENTER_STADIUM_V1 */"
INJECTED = r"""
/* AUREA_MATCH_CENTER_STADIUM_V1 */
let __aureaStadiumMode=false;
const __aureaDrawGameBase=drawGame;
drawGame=function(){
 __aureaDrawGameBase();
 const root=$('stats');
 if(!root||!currentGame)return;
 root.classList.toggle('mc-stadium-mode',__aureaStadiumMode);
 const utility=root.querySelector('.mc-match-utility');
 if(utility&&!utility.querySelector('[data-mc-stadium]')){
  const button=document.createElement('button');
  button.type='button';button.className='mc-stadium-toggle';button.dataset.mcStadium='1';
  button.setAttribute('aria-pressed',String(__aureaStadiumMode));
  button.textContent=__aureaStadiumMode?'Salir del modo estadio':'Modo estadio ↗';
  utility.appendChild(button);
 }
 const header=root.querySelector('.mc-match-hero');
 if(header&&!root.querySelector('.mc-live-strip')){
  const liveNow=currentGame.s?.state==='in';
  const clock=currentGame.s?.clock||'';
  header.insertAdjacentHTML('afterend','<section class="mc-live-strip"><span class="'+(liveNow?'live':'')+'">'+(liveNow?'<i></i> EN DIRECTO':currentGame.s?.state==='post'?'PARTIDO FINALIZADO':'SEGUIMIENTO DEL PARTIDO')+'</span><b>'+(clock?esc(clock):esc(hm(currentGame.m.start)))+'</b><small>'+esc(currentGame.m.league||'Competición')+'</small><button type="button" data-mc-timeline="1">Abrir cronología ↗</button></section>');
 }
};
document.addEventListener('click',e=>{
 const toggle=e.target.closest('#stats [data-mc-stadium]');
 if(toggle){e.preventDefault();e.stopPropagation();__aureaStadiumMode=!__aureaStadiumMode;drawGame();return;}
 const timeline=e.target.closest('#stats [data-mc-timeline]');
 if(timeline){e.preventDefault();e.stopPropagation();__aureaStadiumMode=true;section=3;drawGame();}
},true);
"""
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--package",type=Path,required=True)
 a=p.parse_args()
 web=a.package/"dist";js=web/"signature.js"
 if not js.is_file():raise FileNotFoundError(js)
 content=js.read_text(encoding="utf-8")
 if MARKER not in content:js.write_text(content.rstrip()+"\n\n"+INJECTED.strip()+"\n",encoding="utf-8")
 print("Modo estadio instalado.")
if __name__=="__main__":main()

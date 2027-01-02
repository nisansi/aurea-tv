#!/usr/bin/env python3
"""Replace the legacy sports page with the Áurea Sports Match Center."""
from __future__ import annotations
import argparse, re
from pathlib import Path

MARKER = "/* AUREA_SPORTS_CENTER_V2_FULL_REBUILD */"

INJECTED = r"""
/* AUREA_SPORTS_CENTER_V2_FULL_REBUILD */
const __aureaSportsCenterV2 = (() => {
 const root = $('football');
 const categories = [
  ['Fútbol','⚽'],['Baloncesto','🏀'],['Fórmula 1','🏎️'],['MotoGP','🏁'],
  ['Tenis','🎾'],['Boxeo y UFC','🥊'],['Ciclismo','🚴']
 ];
 const queryState = { value: '' };
 const externalLeagues = [
  {label:'Serie A',slug:'ita.1'},
  {label:'Bundesliga',slug:'ger.1'},
  {label:'Ligue 1',slug:'fra.1'}
 ];
 const externalFixtures = [];
 let externalFetchStarted = false;
 let externalFetchFinished = false;
 const now = () => Date.now();
 const normalizeExternalTeam = value => {
  let name=String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
   .replace(/&/g,' and ').replace(/[^a-z0-9]+/g,' ').trim()
   .replace(/\b(fc|cf|ac|as|ssc|ss|cfc|afc|sc|ogc|losc|rc|calcio|club|stade|de|del|the|and|fsv|tsg|vfb|sco|estac|aj|osc|sv|bc|us|fca|rb|racing|olympique|alsace)\b/g,' ')
   .replace(/\b(?:19|20)\d{2}\b/g,' ')
   .replace(/\b0?\d{1,2}\b/g,' ')
   .replace(/\b[a-z]\b/g,' ')
   .replace(/\s+/g,' ').trim();
  const aliases={
   'internazionale milano':'inter','internazionale':'inter','inter milan':'inter',
   'paris saint germain':'psg','paris sg':'psg',
   'bayern munich':'bayern','bayern munchen':'bayern','fc bayern':'bayern',
   'racing club de lens':'lens','racing club lens':'lens','racing lens':'lens',
   'as monaco':'monaco','ogc nice':'nice',
   'stade brestois':'brest','brestois':'brest','brest':'brest',
   'rennais':'rennes','stade rennais':'rennes',
   'olympique lyonnais':'lyon','o lyonnais':'lyon','lyonnais':'lyon',
   'olympique marseille':'marseille','o marseille':'marseille',
   'borussia monchengladbach':'gladbach','borussia m gladbach':'gladbach','borussia gladbach':'gladbach','monchengladbach':'gladbach',
   'mainz 05':'mainz','fsv mainz':'mainz',
   'koln':'koln','fc koln':'koln','colonia':'koln','cologne':'koln',
   'bayer 04 leverkusen':'leverkusen','bayer leverkusen':'leverkusen',
   'rb leipzig':'leipzig','eintracht frankfurt':'frankfurt',
   'vfb stuttgart':'stuttgart','sc freiburg':'freiburg',
   'werder bremen':'bremen','hamburger sv':'hamburg','fc augsburg':'augsburg'
  };
  return aliases[name]||name;
 };
 const sameExternalTeam = (left,right) => {
  const a=normalizeExternalTeam(left),b=normalizeExternalTeam(right);
  if(!a||!b)return false;
  if(a===b)return true;
  const aa=a.split(' ').filter(x=>x.length>2),bb=b.split(' ').filter(x=>x.length>2);
  return aa.length>0&&bb.length>0&&aa.every(x=>bb.includes(x))&&bb.every(x=>aa.includes(x));
 };
 const fetchExternalFixtures = async () => {
  if(externalFetchStarted)return;
  externalFetchStarted=true;
  const today=new Date(), firstMonth=new Date(today.getFullYear(),today.getMonth(),1), nextMonth=new Date(today.getFullYear(),today.getMonth()+1,1);
  const months=[firstMonth,nextMonth].map(d=>String(d.getFullYear())+String(d.getMonth()+1).padStart(2,'0'));
  const [results,apiFixtures,broadcastPayload]=await Promise.all([
   Promise.allSettled(externalLeagues.map(async competition=>{
    const payloads=await Promise.all(months.map(async month=>{
     const url='https://site.api.espn.com/apis/site/v2/sports/soccer/'+competition.slug+'/scoreboard?dates='+month+'&limit=100';
     const response=await fetch(url,{headers:{'Accept':'application/json'}});
     if(!response.ok)throw new Error('ESPN '+response.status+' · '+competition.label);
     return response.json();
    }));
    return payloads.flatMap(payload=>(payload.events||[]).map(event=>{
     const comp=event.competitions?.[0]||{};
     const competitors=comp.competitors||[];
     const home=competitors.find(x=>x.homeAway==='home')||competitors[0];
     const away=competitors.find(x=>x.homeAway==='away')||competitors[1];
     if(!home||!away)return null;
     const state=event.status?.type?.state||'pre';
     const scoreOf=x=>String(x?.score??'');
     const score=state==='pre'?'':scoreOf(home)+' - '+scoreOf(away);
     const start=Date.parse(event.date);
     if(!Number.isFinite(start))return null;
     const status=event.status||{};
     const homeName=home.team?.displayName||home.team?.name||'Local',awayName=away.team?.displayName||away.team?.name||'Visitante';
     return {external:true,eventId:String(event.id),provider:'ESPN',league:competition.label,home:homeName,away:awayName,homeLogo:home.team?.logo||'',awayLogo:away.team?.logo||'',start,end:start+2*60*60*1000,state:state==='in'?'in':state==='post'?'post':'pre',score,clock:status.displayClock||status.type?.shortDetail||'',channels:[],idx:-1};
    }).filter(Boolean));
   })),
   fetch('./external-fixtures.json?refresh='+Date.now(),{headers:{'Accept':'application/json'},cache:'no-store'})
    .then(response=>response.ok?response.json():null)
    .then(payload=>(Array.isArray(payload?.fixtures)?payload.fixtures:[]).map(item=>{
     const fixture=item.fixture||{},leagueInfo=item.league||{},teams=item.teams||{},home=teams.home||{},away=teams.away||{};
     const league=({61:'Ligue 1',78:'Bundesliga',135:'Serie A'})[Number(leagueInfo.id)];
     const start=Number(fixture.timestamp)*1000,status=String(fixture.status||'').toUpperCase();
     if(!league||!Number.isFinite(start)||!fixture.id||!home.name||!away.name)return null;
     const live=['1H','HT','2H','ET','BT','P'].includes(status);
     const ended=['FT','AET','PEN'].includes(status);
     const goals=item.goals||{},hasScore=goals.home!=null||goals.away!=null;
     const score=hasScore?(goals.home==null?'—':String(goals.home))+' - '+(goals.away==null?'—':String(goals.away)):'';
     return {external:true,eventId:String(fixture.id),provider:'API-Football',league,home:home.name,away:away.name,
      homeLogo:home.logo||'',awayLogo:away.logo||'',start,end:start+2*60*60*1000,
      state:live?'in':ended?'post':'pre',score,clock:fixture.elapsed!=null?String(fixture.elapsed)+'′':'',
      channels:[],idx:-1};
    }).filter(Boolean))
    .catch(()=>[]),
   fetch('./external-broadcasts.json?refresh='+Date.now(),{headers:{'Accept':'application/json'},cache:'no-store'})
    .then(response=>response.ok?response.json():null)
    .then(payload=>payload&&Array.isArray(payload.fixtures)?payload:{fixtures:[]})
    .catch(()=>({fixtures:[]}))
  ]);
  results.forEach(result=>{if(result.status==='fulfilled')externalFixtures.push(...result.value)});
  externalFixtures.push(...apiFixtures);
  const seen=new Set();
  for(let i=externalFixtures.length-1;i>=0;i--){
   const key=externalFixtures[i].eventId;
   if(seen.has(key))externalFixtures.splice(i,1);else seen.add(key);
  }
  const apiRows=externalFixtures.filter(match=>match.provider==='API-Football');
  for(const apiMatch of apiRows){
   const duplicate=externalFixtures.findIndex(match=>match.provider==='ESPN'&&match.league===apiMatch.league
    &&Math.abs(match.start-apiMatch.start)<=15*60*1000
    &&((sameExternalTeam(match.home,apiMatch.home)&&sameExternalTeam(match.away,apiMatch.away))
      ||(sameExternalTeam(match.home,apiMatch.away)&&sameExternalTeam(match.away,apiMatch.home))));
   if(duplicate>=0){
    const espn=externalFixtures[duplicate];
    apiMatch.espnEventId=espn.eventId;
    externalFixtures.splice(duplicate,1);
   }
  }
  const broadcastRows=Array.isArray(broadcastPayload?.fixtures)?broadcastPayload.fixtures:[];
  const madridDate=milliseconds=>{
   const parts=new Intl.DateTimeFormat('en-GB',{
    timeZone:'Europe/Madrid',year:'numeric',month:'2-digit',day:'2-digit'
   }).formatToParts(new Date(milliseconds));
   const values=Object.fromEntries(parts.map(part=>[part.type,part.value]));
   return values.year+'-'+values.month+'-'+values.day;
  };
  const sameBroadcastTeams=(item,candidate)=>(
   (sameExternalTeam(item.home,candidate.home)&&sameExternalTeam(item.away,candidate.away))||
   (sameExternalTeam(item.home,candidate.away)&&sameExternalTeam(item.away,candidate.home))
  );
  let broadcastMatches=0,broadcastOnlyFixtures=0,broadcastDateOnlyMatches=0,broadcastDateOnlyUnmatched=0;
  for(const item of broadcastRows){
   const start=Number(item.timestamp||0)*1000;
   const hasStart=Number.isFinite(start)&&start>0;
   const itemDate=String(item.date||'');
   if(!item.home||!item.away||!item.league)continue;
   let match=externalFixtures.find(candidate=>candidate.league===item.league
    &&sameBroadcastTeams(item,candidate)
    &&(hasStart
      ? Math.abs(candidate.start-start)<=2*60*60*1000
      : !!itemDate&&madridDate(candidate.start)===itemDate));
   if(!match&&!hasStart){
    // Date-only Movistar entries must join a real ESPN/API fixture. Their
    // programme start time is not the football kick-off, so never synthesize
    // a match card or invent a kick-off from it.
    broadcastDateOnlyUnmatched++;
    continue;
   }
   if(!match){
    const state=start>Date.now()?'pre':start+2*60*60*1000>Date.now()?'in':'post';
    const key=[item.league,start,normalizeExternalTeam(item.home),normalizeExternalTeam(item.away)].join(':');
    match={
     external:true,eventId:'ftv:'+key,provider:'FutbolenlaTV',league:item.league,
     home:item.home,away:item.away,homeLogo:'',awayLogo:'',start,end:start+2*60*60*1000,
     state,score:'',clock:'',channels:[],idx:-1
    };
    externalFixtures.push(match);
    broadcastOnlyFixtures++;
   }else if(!hasStart){
    broadcastDateOnlyMatches++;
   }
   match.broadcastChannels=Array.isArray(item.channels)?item.channels:[];
   match.broadcastServices=Array.isArray(item.services)?item.services:[];
   match.broadcastSource=item.source||'FutbolenlaTV';
   match.broadcastSourceUrl=item.source_url||item.movistar_source_url||'';
   broadcastMatches++;
  }
  const daznAppLeagues=new Set(['Serie A','Bundesliga','Ligue 1']);
  for(const match of externalFixtures){
   if(!daznAppLeagues.has(match.league))continue;
   if(!Array.isArray(match.broadcastServices))match.broadcastServices=[];
   const daznLinear=[...externalChannelNames(match),...(match.broadcastChannels||[])]
    .some(name=>/^DAZN\s*[1-4](?:\s|$)/i.test(String(name||'')));
   if(!daznLinear&&!match.broadcastServices.includes('DAZN'))match.broadcastServices.push('DAZN');
  }
  console.info('Áurea external broadcast schedule:',{
   fixtureCount:externalFixtures.length,
   broadcastMatches,
   broadcastOnlyFixtures,
   broadcastDateOnlyMatches,
   broadcastDateOnlyUnmatched,
   sourceFixtures:broadcastRows.length
  });
  externalFixtures.sort((a,b)=>a.start-b.start);
  externalFetchFinished=true;
  render();
 };
 const externalState = m => m.state==='in'?{label:'En directo',kind:'live',score:m.score||''}:m.state==='post'?{label:'Finalizado',kind:'done',score:m.score||''}:{label:'Próximo',kind:'next',score:''};
 const externalVisible = m => {
  if(filterDay>=0&&day(m.start)!==dateAt(filterDay))return false;
  if(league!=='Todas'&&m.league!==league)return false;
  if(phase==='Directos'&&m.state!=='in')return false;
  if(phase==='Próximos'&&(m.state==='in'||m.state==='post'))return false;
  const q=norm(queryState.value.trim());
  return !q||norm([m.league,m.home,m.away].join(' ')).includes(q);
 };
 const externalFixtureCard = m => {
  const st=externalState(m);
  const team=(name,logo)=>'<div class="spro-team-follow spro-external-team"><span class="spro-crest">'+(logo?'<img src="'+attr(logo)+'" alt="" loading="lazy">':crest(name))+'</span><b>'+esc(name)+'</b></div>';
  const detail=m.espnEventId||m.provider==='ESPN'
   ? '<a class="spro-quiet-action" href="https://www.espn.com/soccer/match/_/gameId/'+attr(m.espnEventId||m.eventId)+'" target="_blank" rel="noopener noreferrer">Ficha del partido ↗</a>'
   : m.provider==='FutbolenlaTV'&&m.broadcastSourceUrl
    ? '<a class="spro-quiet-action" href="'+attr(m.broadcastSourceUrl)+'" target="_blank" rel="noopener noreferrer">Agenda TV ↗</a>'
    : '<span class="spro-quiet-action">Calendario API-Football</span>';
  return '<article class="spro-match-card spro-external-match"><div class="spro-card-top"><span class="spro-competition">'+esc(m.league)+'</span><span class="spro-state '+st.kind+'">'+(st.kind==='live'?'<i></i>':'')+st.label+'</span></div><div class="spro-card-date">'+esc(labelDate(m.start))+' <b>'+hm(m.start)+'</b></div><div class="spro-card-teams">'+team(m.home,m.homeLogo)+'<div class="spro-score-wrap">'+(st.score?'<strong class="spro-score">'+esc(st.score)+'</strong>':'<strong class="spro-vs">VS</strong>')+'<small>'+(st.kind==='live'?esc(m.clock||'EN JUEGO'):st.kind==='done'?'RESULTADO':'HORA DE INICIO')+'</small></div>'+team(m.away,m.awayLogo)+'</div><div class="spro-card-channels">'+externalBroadcastMarkup(m)+'</div><div class="spro-card-actions">'+star('m:'+m.start+m.home)+detail+'</div></article>';
 };
 const externalFeatureMatch = m => {
  const st=externalState(m);
  const team=(name,logo)=>'<div class="spro-feature-team">'+(logo?'<img src="'+attr(logo)+'" alt="" loading="lazy">':crest(name))+'<b>'+esc(name)+'</b></div>';
  return '<section class="spro-feature"><div class="spro-feature-art"><span class="spro-art-circle"></span><span class="spro-art-line"></span><span class="spro-art-label">MATCH<br>CENTER</span></div><div class="spro-feature-copy"><div class="spro-eyebrow"><i></i> PARTIDO DESTACADO · '+esc(m.league)+'</div><div class="spro-feature-meta">'+esc(labelDate(m.start))+' · '+hm(m.start)+' <span class="spro-state '+st.kind+'">'+st.label+'</span></div><div class="spro-feature-teams">'+team(m.home,m.homeLogo)+'<div class="spro-feature-score">'+(st.score?'<strong class="spro-score">'+esc(st.score)+'</strong>':'<strong class="spro-vs">VS</strong>')+'<small>'+(st.kind==='live'?esc(m.clock||'EN JUEGO'):'HORA PENINSULAR')+'</small></div>'+team(m.away,m.awayLogo)+'</div><div class="spro-feature-bottom"><span>'+esc(externalBroadcastText(m))+'</span><span>EPG + agenda TV</span></div></div></section>';
 };
 const isLiveMatch = m => m.external ? m.state==='in' : schedules[m.idx]?.state === 'in' || live(m);
 const isEndedMatch = m => m.external ? m.state==='post' : schedules[m.idx]?.state === 'post' || m.end <= now();
 const matchVisible = m => {
  if (filterDay >= 0 && day(m.start) !== dateAt(filterDay)) return false;
  if (league !== 'Todas' && sport === 'Fútbol' && m.league !== league) return false;
  if (phase === 'Directos' && !isLiveMatch(m)) return false;
  if (phase === 'Próximos' && (isLiveMatch(m) || isEndedMatch(m))) return false;
  const q = norm(queryState.value.trim());
  return !q || norm([m.league,m.home,m.away,(m.channels||[]).join(' ')].join(' ')).includes(q);
 };
 const programSport = (p, category) => {
  const c = catalog[p.i] || {};
  const name = c.name || '';
  const text = [p.title,p.genre,name,c.sub,c.category].join(' ');
  if (category === 'Fútbol') return c.category === 'Fútbol' || /f[uú]tbol|football|laliga|liga de campeones|hypermotion|premier league|copa del rey/i.test(text);
  return !!sports[category] && sports[category].test(text);
 };
 const programVisible = p => {
  if (filterDay >= 0 && day(p.start) !== dateAt(filterDay)) return false;
  if (phase === 'Directos' && !live(p)) return false;
  if (phase === 'Próximos' && (live(p) || p.end <= now())) return false;
  const q = norm(queryState.value.trim());
  return !q || norm([p.title,p.genre,catalog[p.i]?.name||''].join(' ')).includes(q);
 };
 const teamAction = name => '<button class="spro-team-follow" data-star="t:'+attr(name)+'" aria-label="'+(has('t:'+name)?'Dejar de seguir ':'Seguir ')+attr(name)+'" aria-pressed="'+has('t:'+name)+'"><span class="spro-crest">'+crest(name)+'</span><b>'+esc(name)+'</b><small>'+(has('t:'+name)?'★ Siguiendo':'＋ Seguir')+'</small></button>';
 const fixtureState = m => {
  if(m.external)return externalState(m);
  const s = mask(m) ? null : schedules[m.idx];
  if (s?.state === 'in' || live(m)) return {label:'En directo',kind:'live',score:s?.score||''};
  if (s?.state === 'post' || m.end <= now()) return {label:'Finalizado',kind:'done',score:s?.score||''};
  return {label:'Próximo',kind:'next',score:''};
 };
 const fixtureScore = m => {
  const s = fixtureState(m);
  if(m.external){const state=externalState(m);return state.score?'<strong class="spro-score">'+esc(state.score)+'</strong>':'<strong class="spro-vs">VS</strong>';}
  if (mask(m)) return '<button class="spro-reveal" data-reveal="'+m.idx+'">Ver marcador</button>';
  if (s.score) return '<strong class="spro-score">'+esc(s.score)+'</strong>';
  if (s.kind === 'done') return '<strong class="spro-vs">FT</strong>';
  return '<strong class="spro-vs">VS</strong>';
 };
 const externalBroadcastAliases = {
  'internazionale':'inter','internazionale milano':'inter','inter milan':'inter',
  'bayern munich':'bayern','bayern munchen':'bayern',
  'paris saint germain':'psg','paris sg':'psg',
  'manchester united':'manchester utd','man utd':'manchester utd','man united':'manchester utd',
  'manchester city':'man city',
  'athletic bilbao':'athletic','athletic club':'athletic',
  'atletico madrid':'atletico','atletico de madrid':'atletico',
  'brighton hove albion':'brighton','leeds united':'leeds',
  'newcastle united':'newcastle','newcastle utd':'newcastle',
  'tottenham hotspur':'spurs','tottenham':'spurs','wolverhampton wanderers':'wolves',
  'borussia dortmund':'dortmund','borussia monchengladbach':'gladbach','monchengladbach':'gladbach',
  'eintracht frankfurt':'frankfurt','bayer leverkusen':'leverkusen','bayer 04 leverkusen':'leverkusen',
  'rb leipzig':'leipzig',
  'olympique lyonnais':'lyon','olympique marseille':'marseille',
  'stade brestois':'brest','stade brestois 29':'brest','brestois':'brest','ogc nice':'nice',
  'losc lille':'lille','lille osc':'lille','rc lens':'lens','racing lens':'lens','racing club lens':'lens','racing club de lens':'lens','racing club strasbourg alsace':'strasbourg','strasbourg alsace':'strasbourg',
  'as monaco':'monaco','stade rennais':'rennes','rennais':'rennes','fc nantes':'nantes',
  'real betis':'betis','real betis balompie':'betis','real sociedad':'sociedad',
  'hellas verona':'verona','udinese calcio':'udinese',
  'parma calcio':'parma','parma calcio 1913':'parma','como 1907':'como',
  'genoa cfc':'genoa','bologna fc':'bologna','ac milan':'milan','ssc napoli':'napoli',
  'as roma':'roma','ss lazio':'lazio','atalanta bc':'atalanta'
 };
 const externalChannelNames = m => {
  const normTeam = value => {
   let normalized=String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
    .replace(/&/g,' and ').replace(/[^a-z0-9]+/g,' ').trim()
    .replace(/\b(fc|cf|ac|as|ssc|ss|cfc|afc|sc|ogc|losc|rc|calcio|club|stade|de|del|the|and)\b/g,' ')
    .replace(/\b(?:19|20)\d{2}\b/g,' ').replace(/\s+/g,' ').trim();
   for(const [source,target] of Object.entries(externalBroadcastAliases).sort((a,b)=>b[0].length-a[0].length)){
    const phrase=new RegExp('(^| )'+source+'(?= |$)','g');
    normalized=normalized.replace(phrase,(_,prefix)=>prefix+target);
   }
   return normalized;
  };
  const home=normTeam(m.home),away=normTeam(m.away),kickoff=Number(m.start);
  if(!home||!away||!Number.isFinite(kickoff))return [];
  const tokens=value=>value.split(' ').filter(x=>x.length>2&&!/^\d+$/.test(x));
  const hasTeam=(title,name)=>{
   const words=new Set(normTeam(title).split(' ').filter(Boolean));
   return words.has(name)||tokens(name).every(token=>words.has(token));
  };
  const sameTeam=(left,right)=>{
   const a=normTeam(left),b=normTeam(right);
   return !!a&&!!b&&a===b;
  };
  // Match the broadcast interval against kick-off, not only its start time.
  // Broadcasters often begin the live programme 60–120 minutes beforehand.
  const overlapsKickoff=program=>{
   const start=Number(program.start),end=Number(program.end);
   return Number.isFinite(start)&&Number.isFinite(end)&&start<end
    &&start>=kickoff-180*60*1000
    &&start<=kickoff+15*60*1000
    &&end>=kickoff-10*60*1000
    &&end<=kickoff+5*60*60*1000;
  };
  const mapped=matches.filter(item=>overlapsKickoff(item)&&(
   (sameTeam(item.home,home)&&sameTeam(item.away,away))||
   (sameTeam(item.home,away)&&sameTeam(item.away,home))
  )).flatMap(item=>Array.isArray(item.channels)?item.channels:[]);
  const listed=events.filter(program=>overlapsKickoff(program)
   &&hasTeam(program.title||'',home)&&hasTeam(program.title||'',away))
   .map(program=>catalog[program.i]?.name);
  return unique([...mapped,...listed].filter(Boolean));
 };
 const channelsMarkup = m => (m.channels||[]).map(n=>catalog.findIndex(c=>c.name===n)).filter(i=>i>=0).map(i=>channel(i)).join('');
 const hasDaznLinear = (m, epgNames=externalChannelNames(m)) =>
  [...epgNames,...(m.broadcastChannels||[])].some(name=>/^DAZN\s*[1-4](?:\s|$)/i.test(String(name||'')));
 const externalBroadcastMarkup = m => {
  const epgNames=externalChannelNames(m);
  const epg=channelsMarkup({...m,channels:epgNames});
  const external=(m.broadcastChannels||[]).filter(name=>!epgNames.includes(name));
  const externalBits=external.map(name=>'<span class="spro-broadcast-external" title="Canal lineal anunciado por la agenda de emisión">'+esc(name)+'</span>').join('');
  // This panel is for the exact linear channel, not the generic streaming platform.
  // DAZN / Movistar app availability is deliberately not presented as a channel.
  const services=(m.broadcastServices||[]).filter(name=>!['DAZN','Movistar Plus+'].includes(name));
  const serviceBits=services.map(name=>'<span class="spro-broadcast-streaming" title="Servicio de streaming; no es un canal lineal">'+esc(name)+' · APP</span>').join('');
  return epg+externalBits+serviceBits||'<span class="spro-no-channel">Sin canal lineal confirmado</span>';
 };
 const externalBroadcastText = m => {
  const epgNames=externalChannelNames(m);
  const services=(m.broadcastServices||[]).filter(name=>!['DAZN','Movistar Plus+'].includes(name));
  const names=[...epgNames,...(m.broadcastChannels||[]),...services.map(name=>name+' · APP')];
  return unique(names).join(' · ')||'Sin canal lineal confirmado';
 };
 const fixtureCard = m => {
  const st = fixtureState(m);
  const channelBits = channelsMarkup(m);
  const prog = progOf(m);
  const quickMosaic = typeof act5 === 'function' && typeof matchKey5 === 'function'
   ? act5('six:'+matchKey5(m),has5('six',matchKey5(m))?'✓ En mosaico':'+ Mosaico') : '';
  return '<article class="spro-match-card">'
   +'<div class="spro-card-top"><span class="spro-competition">'+esc(m.league)+'</span><span class="spro-state '+st.kind+'">'+(st.kind==='live'?'<i></i>':'')+st.label+'</span></div>'
   +'<div class="spro-card-date">'+esc(labelDate(m.start))+' <b>'+hm(m.start)+'</b></div>'
   +'<div class="spro-card-teams">'+teamAction(m.home)+'<div class="spro-score-wrap">'+fixtureScore(m)+'<small>'+(st.kind==='live'?(schedules[m.idx]?.clock||'EN JUEGO'):st.kind==='done'?'RESULTADO':'HORA DE INICIO')+'</small></div>'+teamAction(m.away)+'</div>'
   +'<div class="spro-card-channels">'+(channelBits||'<span class="spro-no-channel">Sin canal confirmado</span>')+'</div>'
   +'<div class="spro-card-actions">'+star('m:'+m.start+m.home)
   +'<button class="spro-quiet-action" data-game="'+m.idx+'">Estadísticas</button>'
   +'<button class="spro-quiet-action" data-action="calendar">Calendario</button>'
   +quickMosaic+alarm(prog)+'</div></article>';
 };
 const featureMatch = m => {
  const st=fixtureState(m);
  return '<section class="spro-feature">'
   +'<div class="spro-feature-art"><span class="spro-art-circle"></span><span class="spro-art-line"></span><span class="spro-art-label">MATCH<br>CENTER</span></div>'
   +'<div class="spro-feature-copy"><div class="spro-eyebrow"><i></i> PARTIDO DESTACADO · '+esc(m.league)+'</div>'
   +'<div class="spro-feature-meta">'+esc(labelDate(m.start))+' <span>·</span> '+hm(m.start)+' <span class="spro-state '+st.kind+'">'+st.label+'</span></div>'
   +'<div class="spro-feature-teams"><div class="spro-feature-team">'+crest(m.home)+'<b>'+esc(m.home)+'</b></div>'
   +'<div class="spro-feature-score">'+fixtureScore(m)+'<small>'+(st.kind==='live'?'EN JUEGO':st.kind==='done'?'FINAL':'HORA PENINSULAR')+'</small></div>'
   +'<div class="spro-feature-team">'+crest(m.away)+'<b>'+esc(m.away)+'</b></div></div>'
   +'<div class="spro-feature-bottom"><span>'+(m.channels?.length?esc(m.channels.join(' · ')):'Sin canal confirmado en la guía')+'</span><button data-game="'+m.idx+'">Abrir seguimiento <b>↗</b></button></div></div></section>';
 };
 const featureProgram = p => '<section class="spro-feature spro-program-feature">'
  +'<div class="spro-feature-art"><span class="spro-art-circle"></span><span class="spro-art-line"></span><span class="spro-art-label">ON AIR</span></div>'
  +'<div class="spro-feature-copy"><div class="spro-eyebrow"><i></i> DEPORTE EN TELEVISIÓN</div>'
  +'<div class="spro-feature-meta">'+(live(p)?'AHORA EN EMISIÓN':esc(labelDate(p.start)+' · '+hm(p.start)))+' <span>·</span> '+esc(catalog[p.i]?.name||'Canal')+'</div>'
  +'<h2>'+esc(p.title)+'</h2><p class="spro-program-description">'+esc((p.description||p.genre||'Programación deportiva disponible en la guía.').slice(0,180))+'</p>'
  +'<div class="spro-feature-bottom"><span>'+esc(catalog[p.i]?.name||'')+'</span><button data-prog="'+p.id+'">Ver programación <b>↗</b></button></div></div></section>';
 const eventCard = p => '<article class="spro-event-card"><div class="spro-event-time">'+(live(p)?'<span class="spro-state live"><i></i> EN DIRECTO</span>':esc(labelDate(p.start)+' · '+hm(p.start)))+'</div>'
  +'<div class="spro-event-info"><b>'+esc(p.title)+'</b><small>'+esc(catalog[p.i]?.name||'Canal')+' · '+esc(p.genre||'Deportes')+'</small></div>'
  +'<button data-prog="'+p.id+'" aria-label="Abrir '+attr(p.title)+'">↗</button></article>';
 const dayMarkup = () => '<div class="spro-day-tabs">'+['Toda la agenda',...days()].map((x,i)=>'<button data-sx="day" data-value="'+(i-1)+'" class="'+((i===0?filterDay<0:filterDay===i-1)?'on':'')+'">'+(i===0?'7 días':x)+'</button>').join('')+'</div>';
 const sportMarkup = () => '<div class="spro-sport-grid">'+categories.map(([name,icon])=>{
  const count=name==='Fútbol'?matches.length:events.filter(p=>programSport(p,name)).length;
  return '<button data-sx="sport" data-value="'+attr(name)+'" class="spro-sport-chip '+(sport===name?'on':'')+'"><span>'+icon+'</span><b>'+esc(name)+'</b><small>'+count+' '+(count===1?'evento':'eventos')+'</small></button>';
 }).join('')+'</div>';
 const filtersMarkup = isFootball => {
  const comp = isFootball ? unique([...top5,...other,...externalLeagues.map(x=>x.label)].filter(n=>matches.some(m=>m.league===n)||externalFixtures.some(m=>m.league===n)))
   : unique(events.filter(p=>programSport(p,sport)).map(p=>(p.genre||'').split(',')[0].trim()).filter(Boolean)).slice(0,6);
  const selectedComp = isFootball?league:group;
  const compButtons = comp.length ? '<div class="spro-filter-line"><span>COMPETICIÓN</span><div>'+['Todas',...comp].map(n=>'<button data-sx="competition" data-value="'+attr(n)+'" class="'+(selectedComp===n?'on':'')+'">'+esc(n)+'</button>').join('')+'</div></div>' : '';
  const phases = ['Todas','Directos','Próximos',...(sport==='Baloncesto'?['NBA','ACB','Euroliga']:['Fórmula 1','MotoGP'].includes(sport)?['Entrenamientos','Clasificación','Sprint','Carrera']:sport==='Tenis'?['ATP','WTA','Grand Slam']:sport==='Boxeo y UFC'?['Boxeo','UFC']:[])];
  const phaseButtons = '<div class="spro-filter-line"><span>ESTADO</span><div>'+phases.map(n=>'<button data-sx="phase" data-value="'+attr(n)+'" class="'+(phase===n?'on':'')+'">'+esc(n)+'</button>').join('')+'</div></div>';
  return compButtons+phaseButtons;
 };
 function render(){
  if(!root)return;
  if(!externalFetchStarted)fetchExternalFixtures();
  const isFootball=sport==='Fútbol';
  const re=sport==='Fútbol'?/f[uú]tbol|football|laliga|liga de campeones|hypermotion|premier league|copa del rey/i:sports[sport];
  const fixtures=isFootball?[...matches.filter(matchVisible),...externalFixtures.filter(externalVisible)].sort((a,b)=>(Number(isLiveMatch(b))-Number(isLiveMatch(a)))||a.start-b.start):[];
  let programs=events.filter(p=>programSport(p,sport)&&programVisible(p)).sort((a,b)=>(Number(live(b))-Number(live(a)))||a.start-b.start);
  if(!isFootball&&phase!=='Todas'&&!['Directos','Próximos'].includes(phase)){
   const rx=phase==='Entrenamientos'?/entrenamiento|libres/i:phase==='Grand Slam'?/wimbledon|roland garros|australia|us open|grand slam/i:new RegExp(norm(phase),'i');
   programs=programs.filter(p=>rx.test(norm(p.title+' '+p.genre)));
  }
  if(!isFootball&&group!=='Todas')programs=programs.filter(p=>norm((p.genre||'').split(',')[0]).includes(norm(group)));
  const allRelevantPrograms=events.filter(p=>programSport(p,sport));
  const livePrograms=allRelevantPrograms.filter(p=>live(p)).sort((a,b)=>a.start-b.start);
  const liveFixtures=isFootball?[...matches.filter(m=>isLiveMatch(m)&&!isEndedMatch(m)),...externalFixtures.filter(m=>m.state==='in')]:[];
  const followedMatches=matches.filter(follow);
  const followedTeams=unique(followedMatches.flatMap(m=>[m.home,m.away]).filter(n=>has('t:'+n)));
  const selectedItems=isFootball?fixtures:programs;
  const featured=isFootball?(liveFixtures[0]||fixtures.find(m=>m.start>=now())||fixtures[0]):(livePrograms[0]||programs.find(p=>p.start>=now())||programs[0]);
  const totalCount=isFootball?matches.length+externalFixtures.length:allRelevantPrograms.length;
  const currentCount=isFootball?liveFixtures.length:livePrograms.length;
  const nextCount=isFootball?matches.filter(m=>m.start>=now()).length+externalFixtures.filter(m=>m.start>=now()).length:allRelevantPrograms.filter(p=>p.start>=now()).length;
  const daysButtons=dayMarkup();
  const liveRows=liveFixtures.slice(0,4).map(m=>m.external?'<a class="spro-live-row" href="'+(m.provider==='FutbolenlaTV'&&m.broadcastSourceUrl?attr(m.broadcastSourceUrl):'https://www.espn.com/soccer/match/_/gameId/'+attr(m.espnEventId||m.eventId))+'" target="_blank" rel="noopener noreferrer"><span class="spro-live-dot"></span><span><b>'+esc(m.home)+' <i>–</i> '+esc(m.away)+'</b><small>'+esc(m.league)+' · '+esc(m.clock||hm(m.start))+'</small></span><strong>'+esc(m.score||'EN JUEGO')+'</strong></a>':'<button class="spro-live-row" data-game="'+m.idx+'"><span class="spro-live-dot"></span><span><b>'+esc(m.home)+' <i>–</i> '+esc(m.away)+'</b><small>'+esc(m.league)+' · '+(schedules[m.idx]?.clock||hm(m.start))+'</small></span><strong>'+(mask(m)?'••':esc(schedules[m.idx]?.score||'EN JUEGO'))+'</strong></button>').join('');
  const liveProgrammeRows=livePrograms.slice(0,4).map(p=>'<button class="spro-live-row" data-prog="'+p.id+'"><span class="spro-live-dot"></span><span><b>'+esc(p.title)+'</b><small>'+esc(catalog[p.i]?.name||'')+' · '+hm(p.start)+'</small></span><strong>TV</strong></button>').join('');
  const livePanel = liveRows||liveProgrammeRows||'<div class="spro-side-empty"><span>◷</span><b>Sin emisiones en directo ahora</b><small>La agenda mostrará aquí los encuentros cuando estén en juego.</small></div>';
  const followingPanel = followedTeams.length
   ? followedTeams.map(n=>'<div class="spro-follow-row">'+crest(n)+'<b>'+esc(n)+'</b><span>Siguiendo</span>'+ '<button data-star="t:'+attr(n)+'" aria-label="Dejar de seguir '+attr(n)+'">×</button></div>').join('')
   : '<div class="spro-side-empty"><span>☆</span><b>Tu zona de equipos</b><small>Usa la estrella de un equipo para crear tu selección personal.</small><button class="spro-side-link" data-go="3">Abrir Mi Áurea ↗</button></div>';
  const agendaMarkup = isFootball
   ? (fixtures.length?fixtures.map(m=>m.external?externalFixtureCard(m):fixtureCard(m)).join(''):'<div class="spro-empty"><span>⚽</span><h3>No hay partidos para estos filtros</h3><p>Prueba otra competición o consulta la programación de los canales deportivos.</p><button data-sx="reset">Restablecer filtros</button></div>')
   : (programs.length?programs.slice(0,60).map(eventCard).join(''):'<div class="spro-empty"><span>✦</span><h3>Sin emisiones para esta selección</h3><p>La guía no contiene eventos deportivos válidos para este deporte y periodo. No añadimos horarios inventados.</p><button data-sx="reset">Restablecer filtros</button></div>');
  const tvPrograms = allRelevantPrograms.filter(p=>p.end>now()).sort((a,b)=>a.start-b.start).slice(0,5);
  const quickChannels = unique(tvPrograms.map(p=>p.i)).map(i=>channel(i)).join('');
  const categoryLabel = isFootball?'PARTIDOS Y RESULTADOS':'PROGRAMACIÓN DE '+sport.toUpperCase();
  const noFeature = '<section class="spro-feature spro-no-feature"><div class="spro-feature-art"><span class="spro-art-circle"></span><span class="spro-art-line"></span><span class="spro-art-label">ÁUREA<br>SPORT</span></div><div class="spro-feature-copy"><div class="spro-eyebrow"><i></i> MATCH CENTER</div><h2>El siguiente gran momento empieza aquí.</h2><p>No hay un encuentro destacado disponible para esta selección ahora mismo. Explora la agenda y la programación deportiva de tus canales.</p></div></section>';
  root.innerHTML =
   '<div class="spro-topbar"><div><span class="spro-brand-mark">A</span><b>ÁUREA <i>SPORT</i></b><small>LIVE MATCH CENTER</small></div><span>'+esc(long(now())[0].toUpperCase()+long(now()).slice(1))+' · HORA PENINSULAR</span></div>'
   +'<section class="spro-hero"><div class="spro-hero-orbit"></div><div class="spro-hero-copy"><div class="spro-eyebrow"><i></i> TU UNIVERSO DEPORTIVO</div><h2>El deporte<br><em>se vive aquí.</em></h2><p>La emoción de cada competición, cada partido y cada emisión. Todo tu deporte, en un solo lugar.</p><div class="spro-hero-actions"><button data-sx="jump">Explorar agenda <b>↓</b></button><button data-five="radar">Radar en directo ↗</button></div></div><div class="spro-hero-visual"><span class="spro-orbit spro-orbit-one"></span><span class="spro-orbit spro-orbit-two"></span><span class="spro-ball">✦</span><small>LIVE<br>SPORTS</small></div><div class="spro-hero-foot"><span>01 / DEPORTES</span><span>UNA EXPERIENCIA ÁUREA</span></div></section>'
   +'<section class="spro-stats"><div><span>◷</span><b>'+totalCount+'</b><small>Eventos en agenda</small></div><div><span>●</span><b>'+currentCount+'</b><small>En directo ahora</small></div><div><span>↗</span><b>'+nextCount+'</b><small>Próximos eventos</small></div><div><span>☆</span><b>'+followedTeams.length+'</b><small>Equipos seguidos</small></div></section>'
   +'<section class="spro-sports-explorer"><div class="spro-section-title"><div><span>DESCUBRE TU DEPORTE</span><h2>Elige tu cancha.</h2></div><small>'+categories.length+' disciplinas</small></div>'+sportMarkup()+'</section>'
   +'<div class="spro-toolbar"><label class="spro-search"><span>⌕</span><input id="sportsSearch" type="search" value="'+attr(queryState.value)+'" placeholder="Buscar equipos, ligas o eventos…" aria-label="Buscar en deportes"><kbd>⌘ K</kbd></label><div class="spro-toolbar-actions"><button data-action="calendar">▦ Calendario</button><button data-five="radar">◉ Radar</button><button data-go="3">☆ Mi selección</button></div></div>'
   +'<div class="spro-feature-grid"><div>'+(featured?(isFootball?(featured.external?externalFeatureMatch(featured):featureMatch(featured)):featureProgram(featured)):noFeature)+'</div><aside class="spro-live-panel"><div class="spro-panel-heading"><div><span>SEÑAL EN TIEMPO REAL</span><h3>Ahora mismo</h3></div><b class="spro-live-count">'+(currentCount||0)+' LIVE</b></div>'+livePanel+'<button class="spro-see-agenda" data-sx="phase" data-value="Directos">Ver directos <b>→</b></button></aside></div>'
   +'<section class="spro-agenda-section" id="sproAgenda"><div class="spro-section-title"><div><span>'+categoryLabel+'</span><h2>La agenda deportiva.</h2><p>Encuentra qué ver y cuándo empieza. Los marcadores aparecen cuando el proveedor los confirma.</p></div><div class="spro-agenda-actions"><button data-five="studio">Áurea Studio ↗</button>'+(isFootball&&codes[league]?'<button data-table="1">Clasificación ↗</button>':'')+'</div></div>'
   +'<div class="spro-filters">'+daysButtons+filtersMarkup(isFootball)+'</div>'
   +'<div class="spro-agenda-count"><b>'+(selectedItems.length)+'</b> '+(selectedItems.length===1?'resultado':'resultados')+' <span>· '+esc(sport)+'</span><button data-sx="reset">Limpiar filtros ×</button></div>'
   +(isFootball?'<div class="spro-match-grid">'+agendaMarkup+'</div>':'<div class="spro-event-list">'+agendaMarkup+'</div>')+'</section>'
   +'<aside class="spro-bottom-grid"><section class="spro-bottom-panel"><div class="spro-panel-heading"><div><span>PERSONALIZA TU EXPERIENCIA</span><h3>Tu equipo, tus reglas.</h3></div>☆</div>'+followingPanel+'<button class="spro-bottom-link" data-go="3">Gestionar mi selección ↗</button></section>'
   +'<section class="spro-bottom-panel"><div class="spro-panel-heading"><div><span>EN LA GUÍA DE ÁUREA</span><h3>Canales deportivos.</h3></div>▣</div><div class="spro-channel-list">'+(quickChannels||'<small class="spro-no-channel">No hay canales deportivos con programación próxima en este momento.</small>')+'</div><small class="spro-footnote">La disponibilidad depende de los horarios publicados en la guía.</small></section></aside>'
   +'<footer class="spro-footer"><span>ÁUREA SPORT · MATCH CENTER</span><span>Marcadores y estadísticas sujetos a disponibilidad del proveedor.</span></footer>';
  const heading=root.querySelector('.spro-topbar');
  root.querySelectorAll('[data-sx="jump"]').forEach(b=>b.onclick=()=>root.querySelector('#sproAgenda')?.scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}));
 }
 return {render};
})();
sportsPage = () => __aureaSportsCenterV2.render();
document.addEventListener('click', e => {
 const b=e.target.closest('[data-sx]'); if(!b || !document.getElementById('football')?.contains(b))return;
 const k=b.dataset.sx, v=b.dataset.value;
 e.preventDefault();e.stopPropagation();
 if(k==='sport'){sport=v;league='Todas';group='Todas';phase='Todas';filterDay=-1;}
 else if(k==='day'){filterDay=Number(v);}
 else if(k==='competition'){if(sport==='Fútbol')league=v;else group=v;}
 else if(k==='phase'){phase=v;}
 else if(k==='reset'){league='Todas';group='Todas';phase='Todas';filterDay=-1;queryState.value='';}
 else if(k==='jump'){document.getElementById('sproAgenda')?.scrollIntoView({behavior:'smooth'});return;}
 __aureaSportsCenterV2.render();
}, true);
document.getElementById('football')?.addEventListener('input', e => {
 if(e.target.id!=='sportsSearch')return;
 const value=e.target.value, pos=e.target.selectionStart;
 queryState.value=value;
 __aureaSportsCenterV2.render();
 const field=document.getElementById('sportsSearch');
 field?.focus();field?.setSelectionRange(pos,pos);
});
"""
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument("--package",type=Path,required=True)
 args=parser.parse_args()
 web=args.package/"dist"
 index,js_path,sw_path=(web/n for n in ("index.html","plus.js","sw.js"))
 for path in (index,js_path,sw_path):
  if not path.is_file():raise FileNotFoundError(path)
 html=index.read_text(encoding="utf-8")
 js=js_path.read_text(encoding="utf-8")
 sw=sw_path.read_text(encoding="utf-8")
 css_source=Path(__file__).with_name("sports-center.css").read_text(encoding="utf-8")
 css_path=web/"sports-center.css"
 css_changed=not css_path.is_file() or css_path.read_text(encoding="utf-8")!=css_source
 css_path.write_text(css_source,encoding="utf-8")
 link='<link rel="stylesheet" href="./sports-center.css?v=2">'
 if link not in html:
  html=re.sub(r'<link rel="stylesheet" href="./sports-center.css\?v=\d+">','',html)
  anchor=re.search(r'<link rel="stylesheet" href="./design-system.css\?v=\d+">',html)
  if not anchor:raise RuntimeError("No se reconoce el enlace al Design System")
  html=html[:anchor.end()]+link+html[anchor.end():]
  index.write_text(html,encoding="utf-8")
 if MARKER in js:
  updated_js=js[:js.index(MARKER)].rstrip()+"\n\n"+INJECTED.strip()+"\n"
 else:
  updated_js=js.rstrip()+"\n\n"+INJECTED.strip()+"\n"
 js_changed=updated_js!=js
 if js_changed:
  js_path.write_text(updated_js,encoding="utf-8")
 match=re.search(r"(const CACHE='aurea-shell-v)(\d+)(')",sw)
 assets=re.search(r"\bassets\s*=\s*\[",sw)
 if not match or not assets:raise RuntimeError("No se reconoce la caché del Service Worker")
 if js_changed or css_changed or "./sports-center.css" not in sw:
  version=int(match.group(2))+1
  sw=sw[:match.start(2)]+str(version)+sw[match.end(2):]
  if "./sports-center.css" not in sw:
   assets=re.search(r"\bassets\s*=\s*\[",sw)
   sw=sw[:assets.end()]+"'./sports-center.css',"+sw[assets.end():]
  sw_path.write_text(sw,encoding="utf-8")
 print("Centro deportivo V2 instalado: portada deportiva, match center, live center, disciplinas, agenda avanzada, seguimiento y canales.")
if __name__=="__main__":
 main()

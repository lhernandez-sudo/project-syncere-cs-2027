"""Launch a three-minute four-screen first-person snack battle royale.

Python standard library only. Automatic spectator game with four shared-world
cameras, themed food guns, original cartoon art, and local music selection.
"""
import argparse
from pathlib import Path
import tempfile
import webbrowser

HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Snack City Royale</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#071226;color:#fff;font-family:Arial,sans-serif;overflow:hidden}
button{cursor:pointer;font:700 15px Arial;border:1px solid #ffffff44;border-radius:9px;padding:12px 19px;background:#142746;color:white}
button:hover{background:#284260}button:focus-visible{outline:3px solid #ffe071;outline-offset:3px}
.primary{background:#ffe071;color:#18233a;border:0;font-size:21px;padding:17px 34px}.primary:hover{background:#ffeaa3}
#stage{height:100vh;display:flex;align-items:center;justify-content:center}canvas{width:min(100vw,177.777vh);height:min(100vh,56.25vw);display:block}
#controls{position:fixed;bottom:13px;right:18px;display:flex;gap:7px;z-index:4}#controls button{padding:9px 12px;background:#0a193ad9;font-size:13px}
.overlay{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;background:#061022bf;z-index:3;padding:20px}
.intro{max-width:1020px;width:100%;padding:40px 45px;border:1px solid #ffffff25;border-radius:22px;background:linear-gradient(135deg,#122747,#09152c);box-shadow:0 25px 100px #0008;text-align:center}
.kicker{letter-spacing:5px;color:#70e6d2;font-size:14px;font-weight:bold}.intro h1{font-size:clamp(40px,6vw,78px);letter-spacing:-3px;line-height:.95;margin:20px 0;color:#ffe071}
.subtitle{font-size:19px;color:#c0cde3;line-height:1.5}.teams{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:27px 0}.team{padding:18px 8px;border-top:5px solid var(--color);background:#ffffff08;border-radius:4px 4px 12px 12px}.team strong{display:block;font-size:23px;color:var(--color)}.team span{display:block;font-size:13px;color:#d4dceb;margin-top:8px}.actions{display:flex;gap:12px;align-items:center;justify-content:center;flex-wrap:wrap}.hint{font-size:13px;color:#9cadc8;margin-top:18px}
[hidden]{display:none!important}#tickets{display:none}#pauseLabel{position:fixed;top:45%;left:0;right:0;text-align:center;pointer-events:none;font-size:72px;font-weight:900;color:#ffe071;text-shadow:0 4px 20px #000;z-index:5}
@media(max-width:650px){.intro{padding:24px 18px}.team strong{font-size:17px}.team span{font-size:11px}.teams{gap:5px}.kicker{letter-spacing:2px}.subtitle{font-size:15px}}
@media print{@page{size:letter;margin:.4in}body{background:white;overflow:visible;color:black}#stage,.overlay,#controls,#pauseLabel{display:none!important}#tickets{display:grid!important;grid-template-columns:repeat(3,1fr);gap:.12in}.ticket{border:2px dashed #111;border-top:7px solid #111;height:1.53in;padding:.12in;break-inside:avoid;text-align:center}.ticket small{font-size:9pt}.ticket b{display:block;font-size:20pt;margin:8px 0}.ticket em{font-size:10pt;font-style:normal}.ticket .number{font-size:10pt;margin-top:7px}}
</style></head><body>
<main id="stage"><canvas id="game" width="1600" height="900" aria-label="Four simultaneous first-person shooter views with snack-themed guns"></canvas></main>
<section class="overlay" id="lobby"><div class="intro">
<div class="kicker">FOUR SNACKS. ONE CITY. NO VALID DRIVERS LICENSES.</div><h1>SNACK CITY<br>ROYALE</h1>
<p class="subtitle">Four teams. Eighteen tickets. Zero athletic qualifications.<br>A three-minute first-person shootout. Four live screens. Last snack standing wins.</p>
<div class="teams"><div class="team" style="--color:#ffd35c"><strong>CHEESY</strong><span>The Big Cheddar</span></div><div class="team" style="--color:#ff7394"><strong>JUICY</strong><span>Lord of the Squeeze</span></div><div class="team" style="--color:#6ed9ff"><strong>CRISPY</strong><span>Crunch Time Criminal</span></div><div class="team" style="--color:#b7f774"><strong>SPICY</strong><span>The Mild Inconvenience</span></div></div>
<div class="actions"><button class="primary" id="start">LET THE NONSENSE BEGIN</button><button id="print">Print 18 tickets</button><button id="shuffle">Shuffle ticket teams</button></div>
<p class="hint">Hand out tickets as students enter. Cheer for your ticket's team.<br>Space: pause &nbsp; F: fullscreen &nbsp; M: music &nbsp; Equal odds. Four first-person screens. One extremely questionable champion.</p>
<p class="hint" id="ticketSummary"></p><p class="hint" id="musicStatus" role="status">Soundtrack: built-in pop. You can choose a local audio file.</p>
</div></section>
<div id="pauseLabel" hidden>OFFICIAL SNACK BREAK</div>
<nav id="controls" aria-label="Show controls"><button id="pause" disabled>Pause</button><button id="mute">Music: ON</button><button id="chooseMusic">Choose music file</button><input id="musicFile" type="file" accept="audio/*" hidden><button id="full">Fullscreen</button><button id="again" hidden>New race</button></nav>
<section id="tickets" aria-label="Printable team tickets"></section>
<script>
'use strict';
const DURATION=180,FINISH=166;
const canvas=document.getElementById('game'),c=canvas.getContext('2d');
const $=id=>document.getElementById(id);
let rng,champion=0,rank=[],encounters=[],players=[],ticketTeams=[],running=false,paused=false,finished=false,elapsed=0,startTime=0,pauseTime=0,music=true,audio=null,beat=0,nextBeat=0,audioBus=null,echoBus=null,noiseBuffer=null,customMusic=null,customUrl=null,lastFxSlot='';
const teams=[{name:'CHEESY',nick:'The Big Cheddar',color:'#ffd35c',dark:'#c27420',move:'FONDUE OF DOOM',quip:'Built different. Mostly dairy.'},{name:'JUICY',nick:'Lord of the Squeeze',color:'#ff7394',dark:'#a82d62',move:'PULP PRESSURE 9000',quip:'100% juice. 0% technique.'},{name:'CRISPY',nick:'Crunch Time Criminal',color:'#6ed9ff',dark:'#267aad',move:'AIR-FRYER ARTILLERY',quip:'No thoughts. Just crunch.'},{name:'SPICY',nick:'The Mild Inconvenience',color:'#b7f774',dark:'#558b36',move:'HOT SAUCE: FINAL BOSS',quip:'Banned from the group chat.'}];
function randomInt(n){const a=new Uint32Array(1);crypto.getRandomValues(a);const limit=Math.floor(4294967296/n)*n;if(a[0]>=limit)return randomInt(n);return a[0]%n}
function seeded(s){return()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function mix(a,random=()=>randomInt(1000000)/1000000){a=a.slice();for(let i=a.length-1;i>0;i--){let j=Math.floor(random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function label(text,x,y,size=24,color='#fff',align='center',weight=800){c.fillStyle=color;c.font=`${weight} ${size}px Arial`;c.textAlign=align;c.textBaseline='middle';c.fillText(text,x,y)}
function roundRect(x,y,w,h,r,fill){c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill()}
function ellipse(x,y,rx,ry,fill){c.beginPath();c.ellipse(x,y,rx,ry,0,0,Math.PI*2);c.fillStyle=fill;c.fill()}
function star(x,y,r,fill){c.save();c.translate(x,y);c.beginPath();for(let i=0;i<10;i++){const a=i*Math.PI/5-Math.PI/2,rr=i%2?r*.43:r;i?c.lineTo(Math.cos(a)*rr,Math.sin(a)*rr):c.moveTo(Math.cos(a)*rr,Math.sin(a)*rr)}c.closePath();c.fillStyle=fill;c.fill();c.restore()}
function mascot(id,x,y,scale=1,pose=0,flip=false,attack=false){
 const team=teams[id];c.save();c.translate(x,y);if(flip)c.scale(-1,1);c.scale(scale,scale);c.rotate(Math.sin(pose)*.055);
 ellipse(0,48,45,9,'#0005');
 c.lineWidth=12;c.strokeStyle=team.dark;c.lineCap='round';
 const stride=Math.sin(pose)*17;
 for(const side of[-1,1]){c.beginPath();c.moveTo(side*17,22);c.lineTo(side*21+stride*side,47);c.stroke();roundRect(side*22-12+stride*side,43,28,13,5,'#f2f5ff')}
 for(const side of[-1,1]){c.beginPath();c.moveTo(side*27,-8);c.lineTo(side*48+(attack&&side===1?30:0),-5+(attack&&side===1?-24:Math.sin(pose+side)*17));c.stroke();ellipse(side*48+(attack&&side===1?30:0),-5+(attack&&side===1?-24:Math.sin(pose+side)*17),13,12,'#fff')}
 if(id===0){c.beginPath();c.moveTo(-36,29);c.lineTo(-29,-40);c.lineTo(39,22);c.closePath();c.fillStyle=team.color;c.fill();for(const [xx,yy,rr] of[[-15,-8,7],[-18,17,5],[13,16,6]])ellipse(xx,yy,rr,rr,'#e7a62c')}
 if(id===1){roundRect(-29,-37,58,69,12,team.color);c.fillStyle='#ffe3e9';c.fillRect(-23,-28,46,13);c.strokeStyle='#78e2ed';c.lineWidth=8;c.beginPath();c.moveTo(10,-35);c.lineTo(18,-64);c.lineTo(34,-69);c.stroke();label('JUICE',0,15,11,'#84304a')}
 if(id===2){roundRect(-31,-21,62,54,10,team.color);for(let i=0;i<5;i++){c.save();c.translate(-23+i*11,-24);c.rotate((i-2)*.13);roundRect(-4,-30,9,46,3,'#ffe08a');c.restore()}c.strokeStyle='#287ca8';c.lineWidth=2;for(let yy=-10;yy<25;yy+=10){c.beginPath();c.moveTo(-25,yy);c.lineTo(25,yy);c.stroke()}}
 if(id===3){c.fillStyle=team.color;c.beginPath();c.moveTo(-23,-30);c.bezierCurveTo(38,-48,41,24,-15,39);c.bezierCurveTo(-6,18,-38,5,-23,-30);c.fill();c.strokeStyle='#418e45';c.lineWidth=8;c.beginPath();c.moveTo(0,-30);c.quadraticCurveTo(4,-58,23,-52);c.stroke()}
 c.fillStyle='#17233b';for(const side of[-1,1])ellipse(side*11,-7,5,7,'#17233b');c.strokeStyle='#17233b';c.lineWidth=3;c.beginPath();c.arc(2,4,10,.1,Math.PI-.1);c.stroke();
 if(attack){c.strokeStyle='#17233b';c.lineWidth=4;c.beginPath();c.moveTo(-18,-21);c.lineTo(-5,-16);c.moveTo(5,-16);c.lineTo(18,-21);c.stroke()}
 c.restore();
}
function weapon(id,x,y,scale=1,flip=false,phase=0,firing=false){
 c.save();c.translate(x,y);if(flip)c.scale(-1,1);c.scale(scale,scale);c.translate(53,-20);c.rotate(Math.sin(phase)*.08);
 if(id===0){roundRect(-21,-22,61,39,8,'#ba6330');ellipse(9,-21,30,9,'#ffe078');roundRect(-12,13,14,22,3,'#773e25');roundRect(30,-6,37,15,4,'#ffbb42');ellipse(65,1,8,11,'#ffdf71');label('FONDUE',7,0,9,'#fff4bc');for(let i=0;i<3;i++){ellipse(-8+i*15,-27-Math.sin(phase+i)*3,3,5,'#ffd35c')}if(firing)ellipse(75,0,15,8,'#ffe483')}
 if(id===1){roundRect(-16,-27,55,48,8,'#ad3765');roundRect(-11,-22,45,28,5,'#ffb5c5');c.fillStyle='#f96c9c';c.fillRect(-8,-7-Math.sin(phase)*3,39,11);roundRect(33,-5,37,12,4,'#77d8e5');c.strokeStyle='#74d4d9';c.lineWidth=5;c.beginPath();c.moveTo(-4,-27);c.lineTo(6,-43);c.lineTo(29,-43);c.stroke();roundRect(-5,17,14,20,4,'#6c2849');label('PULP',11,-9,9,'#9b2851');if(firing)ellipse(76,0,10,7,'#ff9fba')}
 if(id===2){roundRect(-23,-29,73,54,11,'#253c53');roundRect(-18,-23,63,18,5,'#5ab5d7');roundRect(-13,-2,55,22,5,'#f1aa43');roundRect(9,3,23,6,2,'#24384d');roundRect(42,-7,29,19,4,'#304d65');label('AIR FRY',13,-14,8,'#e9f8ff');for(let i=0;i<3;i++){roundRect(57+i*6,-10-i*5,5,23,2,'#ffe18b')}if(firing){for(let i=0;i<3;i++){c.strokeStyle='#fff2c9';c.lineWidth=2;c.beginPath();c.moveTo(-12+i*17,-35);c.quadraticCurveTo(-20+i*17,-45,-8+i*17,-52);c.stroke()}}}
 if(id===3){roundRect(-14,-22,43,48,9,'#d33030');roundRect(-5,-34,24,13,4,'#f6b343');roundRect(20,-5,48,15,4,'#aa1b24');roundRect(-2,23,13,16,4,'#6b2530');label('HOT',7,1,11,'#fff4c8');c.strokeStyle='#ffbb60';c.lineWidth=3;c.beginPath();c.moveTo(-10,17);c.lineTo(-30,24);c.lineTo(-38,14);c.stroke();if(firing){ellipse(79,1,20,10,'#ff6533');ellipse(75,1,12,6,'#ffe27a')}}
 c.restore();
}
function foodAttack(id,x1,x2,y,t,power=1){
 c.save();const dx=x2-x1;
 if(id===0||id===1){c.lineCap='round';c.lineWidth=(id===0?16:11)*power;c.strokeStyle=id===0?'#ffc73f':'#ff83a8';c.beginPath();c.moveTo(x1,y);c.bezierCurveTo(x1+dx*.35,y-24*power,x1+dx*.65,y+15*power,x2,y+Math.sin(t*11)*12);c.stroke();c.lineWidth=4*power;c.strokeStyle=id===0?'#ffe895':'#ffd2e1';c.stroke();for(let i=0;i<12;i++){let u=(t*1.7+i/12)%1;ellipse(x1+dx*u,y+Math.sin(u*12+t)*12+u*u*22,5*power,3*power,id===0?'#ffd259':'#ffb0cc')}}
 if(id===2){for(let i=0;i<13;i++){const u=(t*1.5+i/13)%1;c.save();c.translate(x1+dx*u,y-Math.sin(u*Math.PI)*80+(i%3-1)*22);c.rotate(t*9+i);roundRect(-15*power,-3*power,30*power,7*power,2,'#ffe08a');c.fillStyle='#b77c2d';c.fillRect(-10*power,-2*power,5*power,2*power);c.restore()}}
 if(id===3){for(let i=0;i<28;i++){const u=(t*2+i/28)%1,spread=(8+u*50)*power;c.globalAlpha=(1-u)*.85;ellipse(x1+dx*u,y+Math.sin(i*7+t*13)*spread,(16+u*25)*power,(6+u*18)*power,i%3===0?'#ffe28b':i%3===1?'#ff9a35':'#f24e35')}}
 c.restore();
}
function foodReaction(id,x,y,scale=1,t=0){
 c.save();c.translate(x,y);c.scale(scale,scale);
 if(id===0){ellipse(0,-28,39,10,'#ffd35cdd');for(let i=0;i<5;i++){const xx=-30+i*15;roundRect(xx,-28,9,25+Math.sin(i+t*4)*9,4,'#ffce4cdd')}label('NACHO DAY',0,73,12,'#ffe397')}
 if(id===1){for(let i=0;i<9;i++){const a=i*2.4+t,r=40+(i%3)*7;ellipse(Math.cos(a)*r,Math.sin(a)*r,4,8,'#ff9cbe')}label('PULP TRAUMA',0,73,12,'#ffbad0')}
 if(id===2){for(let i=0;i<22;i++){const a=i*2.4,rr=22+(i%4)*8;roundRect(Math.cos(a)*rr-3,Math.sin(a)*rr-8,7,6,2,i%2?'#ffda85':'#b8752e')}label('EXTRA CRISPY',0,73,12,'#ffe4a5')}
 if(id===3){for(let i=0;i<6;i++){const yy=-45-((t*35+i*13)%60);ellipse((i%2?1:-1)*(16+i*3),yy,10+(i%3)*4,7,'#ffd3bb99')}label('SPICE REGRET',0,73,12,'#ffac79')}
 c.restore();
}


function assignTickets(){ticketTeams=mix(Array.from({length:18},(_,i)=>i%4));$('tickets').innerHTML=ticketTeams.map((t,i)=>`<article class="ticket"><small>SNACK CITY ROYALE • ADMIT ONE</small><b>${teams[t].name}</b><em>${teams[t].nick}</em><div class="number">TICKET ${String(i+1).padStart(2,'0')} • CHEER LOUDLY</div></article>`).join('');$('ticketSummary').textContent=teams.map((t,i)=>`${t.name}: ${ticketTeams.filter(x=>x===i).length} tickets`).join('   /   ')}
function smooth(a,b,x){let u=Math.max(0,Math.min(1,(x-a)/(b-a)));return u*u*(3-2*u)}

const baseRoute=[[620,340],[960,340],[960,580],[620,580]];
function alongRoute(d){const perimeter=1160;d=((d%perimeter)+perimeter)%perimeter;for(let i=0;i<4;i++){let a=baseRoute[i],b=baseRoute[(i+1)%4],length=Math.hypot(b[0]-a[0],b[1]-a[1]);if(d<=length)return{x:a[0]+(b[0]-a[0])*d/length,y:a[1]+(b[1]-a[1])*d/length};d-=length}return{x:620,y:340}}
function basePosition(id,t){return alongRoute(t*(67+id*4)+players[id].offset)}
function alive(id,t){return t<players[id].outAt}
function positionAt(id,t){
 const out=players[id].outAt;
 if(t>out)return positionAt(id,out);
 let pos=basePosition(id,t);
 for(const e of encounters){if(!e.pair.includes(id)||t<e.start-4||t>e.end+4)continue;const side=e.pair.indexOf(id)===0?-1:1,target={x:800+side*140,y:e.y};
  if(t<e.start){const u=smooth(e.start-4,e.start,t),from=basePosition(id,e.start-4);return{x:from.x+(target.x-from.x)*u,y:from.y+(target.y-from.y)*u}}
  if(t<=e.end){return{x:target.x+side*Math.sin((t-e.start)*8)*7,y:target.y+Math.sin((t-e.start)*6)*3}}
  const u=smooth(e.end,e.end+4,t),to=basePosition(id,e.end+4);return{x:target.x+(to.x-target.x)*u,y:target.y+(to.y-target.y)*u};
 }
 return pos;
}
function healthAt(id,t){if(!alive(id,t))return 0;let hp=100;for(const e of encounters)if(e.pair.includes(id)){const amount=e.winner===id?3:14;hp-=amount*smooth(e.start,e.end,t)}return Math.max(12,Math.round(hp))}
function newShow(){
 if(customMusic){customMusic.pause();customMusic.currentTime=0}
 rng=seeded(randomInt(4294967296));champion=randomInt(4);rank=[champion,...mix([0,1,2,3].filter(i=>i!==champion),rng)];
 players=teams.map((team,id)=>({id,offset:rng()*1160,outAt:id===rank[3]?80:id===rank[2]?125:id===rank[1]?166:Infinity}));
 const slots=[[20,27],[40,47],[59,66],[73,80],[94,101],[118,125],[142,149],[158,166]];
 const first=mix([[0,1],[2,3],[0,2],[1,3],[0,3],[1,2]],rng);
 encounters=slots.map(([start,end],i)=>{let pair,winner,knockout=false;
  if(i===3){pair=[rank[Math.floor(rng()*3)],rank[3]];winner=pair[0];knockout=true}
  else if(i===5){pair=[rank[Math.floor(rng()*2)],rank[2]];winner=pair[0];knockout=true}
  else if(i===7){pair=[rank[0],rank[1]];winner=rank[0];knockout=true}
  else if(i>=4){pair=[rank[0],rank[1]];winner=pair[Math.floor(rng()*2)]}
  else{pair=first[i];winner=pair[Math.floor(rng()*2)]}
  return{start,end,pair,winner,knockout,y:i%2?580:340,round:i+1};
 });
 elapsed=0;running=false;paused=false;finished=false;beat=0;nextBeat=0;lastFxSlot='';$('pause').disabled=true;$('pause').textContent='Pause';$('pauseLabel').hidden=true;$('again').hidden=true;draw(0);
}
function stageAt(t){if(t<6)return'intro';if(t>=FINISH)return'victory';return encounters.some(e=>t>=e.start&&t<=e.end)?'battle':'race'}
function scene(t){
 const bg=c.createLinearGradient(0,120,0,800);bg.addColorStop(0,'#18203e');bg.addColorStop(1,'#342346');c.fillStyle='#071226';c.fillRect(0,0,1600,900);c.fillStyle=bg;c.fillRect(45,145,1510,632);
 c.fillStyle='#173e54';c.fillRect(45,145,110,632);for(let i=0;i<12;i++){c.strokeStyle='#69d3d633';c.beginPath();c.moveTo(55,170+i*47);c.lineTo(140,170+i*47+Math.sin(t+i)*7);c.stroke()}
 c.fillStyle='#293147';for(const y of[340,580])c.fillRect(155,y-42,1400,84);for(const x of[270,620,960,1300])c.fillRect(x-42,145,84,632);
 c.strokeStyle='#ecd89088';c.lineWidth=2;c.setLineDash([18,22]);for(const y of[340,580]){c.beginPath();c.moveTo(155,y);c.lineTo(1555,y);c.stroke()}for(const x of[270,620,960,1300]){c.beginPath();c.moveTo(x,145);c.lineTo(x,777);c.stroke()}c.setLineDash([]);
 const blocks=[{x:350,y:180,w:180,h:95,name:'CHEESE BANK',color:'#d5ad4a'},{x:695,y:185,w:180,h:90,name:'JUICE & DESIST',color:'#d9689c'},{x:1040,y:175,w:175,h:100,name:'FRY-BY DINER',color:'#65b9ce'},{x:350,y:410,w:180,h:95,name:'SPICE PD',color:'#a3c264'},{x:695,y:410,w:180,h:95,name:'THE FOOD COURT',color:'#b78de0'},{x:1040,y:415,w:180,h:95,name:'GROUP CHAT HQ',color:'#c79c6e'},{x:350,y:655,w:180,h:85,name:'NO REFUNDS',color:'#a6b1d4'},{x:695,y:655,w:180,h:85,name:'TOTALLY LEGAL',color:'#dc8caf'},{x:1040,y:650,w:175,h:90,name:'HOT PARKING',color:'#ecac70'}];
 for(const b of blocks){roundRect(b.x+8,b.y+13,b.w,b.h,4,'#0005');roundRect(b.x,b.y,b.w,b.h,4,'#121d33');roundRect(b.x,b.y-8,b.w,b.h-10,4,b.color);c.fillStyle='#223653';for(let row=0;row<2;row++)for(let col=0;col<5;col++)c.fillRect(b.x+12+col*33,b.y+10+row*22,17,11);roundRect(b.x-5,b.y+b.h-22,b.w+10,23,2,'#0b1126');label(b.name,b.x+b.w/2,b.y+b.h-11,12,b.color)}
 for(const x of[195,565,905,1240,1470])for(const y of[260,660]){c.strokeStyle='#b88765';c.lineWidth=5;c.beginPath();c.moveTo(x,y+26);c.lineTo(x+5,y);c.stroke();for(let i=0;i<6;i++){c.save();c.translate(x+5,y);c.rotate(i*Math.PI/3+Math.sin(t*2+x)*.05);ellipse(14,0,22,5,'#4b9c80');c.restore()}}
 // Crosswalks and traffic lights stay fixed in the neighborhood.
 for(const x of[620,960])for(const y of[340,580]){c.fillStyle='#e9e5d47a';for(let k=0;k<5;k++)c.fillRect(x-30+k*14,y-53,8,13);roundRect(x+49,y-62,9,25,3,'#111');ellipse(x+53.5,y-55,3,3,(Math.floor(t/10)%2)?'#ff6868':'#84edbd')}
 const radius=740-490*smooth(32,154,t);c.save();c.beginPath();c.rect(45,145,1510,632);c.arc(800,470,radius,0,Math.PI*2,true);c.clip('evenodd');c.fillStyle='#922c8b44';c.fillRect(45,145,1510,632);c.restore();c.save();c.beginPath();c.rect(45,145,1510,632);c.clip();c.beginPath();c.arc(800,470,radius,0,Math.PI*2);c.strokeStyle='#e588e8';c.lineWidth=3;c.setLineDash([13,8]);c.stroke();c.restore();
}
function car(x,y,color,angle=0,police=false){c.save();c.translate(x,y);c.rotate(angle);ellipse(0,5,42,22,'#0006');roundRect(-35,-20,17,9,3,'#090d19');roundRect(16,-20,17,9,3,'#090d19');roundRect(-35,12,17,9,3,'#090d19');roundRect(16,12,17,9,3,'#090d19');roundRect(-38,-15,76,31,9,color);roundRect(-13,-12,31,24,5,'#182b45');c.fillStyle='#bce8f0';c.fillRect(20,-10,7,20);c.fillStyle='#ffefae';c.fillRect(32,-11,5,6);c.fillRect(32,6,5,6);if(police){c.fillStyle='#ff526f';c.fillRect(-4,-16,8,7);c.fillStyle='#58baff';c.fillRect(4,-16,8,7)}c.restore()}
function drawTraffic(t){for(let i=0;i<5;i++){const x=170+((t*(32+i*4)+i*210)%1360);car(x,i%2?556:364,['#8496bb','#d28cac','#e1bf78','#73a7a3','#b0a2ca'][i],0)}if(t>34&&t<160){for(let i=0;i<2;i++){const p=alongRoute(t*76-125-i*160);car(p.x,p.y,'#d6dce8',0,true);ellipse(p.x+(i?12:-12),p.y-25,6+Math.sin(t*14)*2,6,i?'#55afff':'#ff557b')}}}
function drawLoot(t){for(const start of[32,54,106,134]){if(t<start||t>start+8)continue;const u=(t-start)/8,x=800,y=175+Math.min(1,u*2)*160;ellipse(x,y+25,33,8,'#0005');roundRect(x-17,y,34,29,4,'#ffe071');label('LOOT',x,y+15,9,'#18233a');if(u<.5){c.strokeStyle='#d3c5fa';c.lineWidth=2;for(const dx of[-28,28]){c.beginPath();c.moveTo(x+dx,y-45);c.lineTo(x,y);c.stroke()}ellipse(x,y-50,40,17,'#d3a5ed')}label(['WEAPON DROP: LUNCH MONEY NOT INCLUDED','SUPPLY DROP: PROBABLY EXPIRED','LEGENDARY LOOT: A WORKING CHARGER','LOOT DROP: EMOTIONAL SUPPORT NUGGETS'][[32,54,106,134].indexOf(start)],800,180,19,'#ffe071')}}
function drawContestants(t){
 const encounter=encounters.find(e=>t>=e.start&&t<=e.end);
 for(const id of[0,1,2,3]){const pos=positionAt(id,t),out=!alive(id,t);const near=positionAt(id,Math.min(t+.05,players[id].outAt)),angle=Math.atan2(near.y-pos.y,near.x-pos.x);if(out){car(pos.x,pos.y,'#525363',angle);for(let k=0;k<3;k++){const u=(t*.7+k*.3)%1;ellipse(pos.x+(k-1)*11,pos.y-20-u*40,8+u*12,8,'#a5a2b066')}label('BASTED',pos.x,pos.y-61,18,'#ff869f');continue}
  c.save();if(encounter&&encounter.pair.includes(id)){c.shadowColor=teams[id].color;c.shadowBlur=25}car(pos.x,pos.y,teams[id].color,encounter&&encounter.pair.includes(id)?0:angle);c.restore();mascot(id,pos.x,pos.y-30,.48,t*10,id%2===1,!!encounter&&encounter.pair.includes(id));label(teams[id].name,pos.x,pos.y-86,17,teams[id].color);if(encounter&&encounter.pair.includes(id))weapon(id,pos.x,pos.y-40,.65,encounter.pair.indexOf(id)===1,t*8,true);
 }
 if(encounter){const u=(t-encounter.start)/(encounter.end-encounter.start),turn=Math.floor(u*8)%2,actor=encounter.pair[turn],victim=encounter.pair[1-turn],a=positionAt(actor,t),v=positionAt(victim,t);foodAttack(actor,a.x,v.x,a.y-40,t,.65);if(u>.4)foodReaction(actor,v.x,v.y-25,.65,t);roundRect(330,692,940,64,12,'#081027eb');label(`${teams[actor].name}: ${teams[actor].move}`,800,713,22,teams[actor].color);label(encounter.knockout?'ELIMINATION SHOWDOWN!':'FOOD COURT DISAGREEMENT: ESCALATED',800,742,15,'#ddd4eb')}
 // Elimination celebrations show the wreck in place, not a disappearing player.
 for(const id of[rank[3],rank[2],rank[1]]){const since=t-players[id].outAt;if(since>=0&&since<4){label(`${teams[id].name} HAS BEEN BASTED`,800,280,40,teams[id].color);label(['SENT BACK TO THE CAFETERIA','RESPAWNING IN THIRD PERIOD','YOUR LUNCH BREAK HAS EXPIRED'][[rank[3],rank[2],rank[1]].indexOf(id)],800,325,22,'#fff')}}
}
function header(t){label('SNACK CITY SHOOTOUT',53,48,36,'#ffcf7b','left');label('FOUR FIRST-PERSON FEEDS • THREE MINUTES • LAST SNACK STANDING',55,91,14,'#b7b5d6','left');const remain=Math.ceil(Math.max(0,DURATION-t));label(`${Math.floor(remain/60)}:${String(remain%60).padStart(2,'0')}`,1544,48,43,'#fff','right');label(`${teams.filter((_,id)=>alive(id,t)).length} LEFT`,1544,93,22,'#9cf1d4','right');const wanted=Math.min(5,1+Math.floor(t/30));for(let i=0;i<5;i++)star(1138+i*32,50,11,i<wanted?'#ffe08b':'#3b3c58');label('WANTED: FOR FOOD CRIMES',1204,91,12,'#b7b5d6');}
function hud(t){teams.forEach((team,id)=>{const x=48+id*389,out=!alive(id,t),hp=healthAt(id,t);roundRect(x,803,370,73,12,'#142039');label(team.name,x+16,825,24,out?'#6f758c':team.color,'left');label(out?'BASTED':`HP ${hp}  •  ${team.nick}`,x+16,849,12,out?'#ff8296':'#c1c7dd','left');roundRect(x+190,820,160,10,4,'#ffffff17');if(hp>0)roundRect(x+190,820,160*hp/100,10,4,team.color)});}
const jokes=['THE POLICE ARE INVESTIGATING A DRIVE-BY FONDUE','JUICY HAS NO LICENSE, ONLY A JUICE BOX','CRISPY CALLS THIS MEAL PREP','SPICY HAS FIVE STARS ON YELP AND A WARRANT','THE GPS SAID MAKE A U-TURN. THEY MADE A MISTAKE.','THE GETAWAY DRIVER IS A LUNCHABLE','THE WHOLE CITY SMELLS LIKE AIR FRYER','CHEESY HAS COMMITTED GRAND THEFT NACHO','THE SAFE ZONE IS SHRINKING. SO IS THE BUDGET.','THIS IS WHY THE FIELD TRIP GOT CANCELLED'];
function confetti(t){for(let i=0;i<110;i++){const x=(i*79+Math.sin(t+i)*38)%1600,y=(t*110+i*47)%1000-50;c.save();c.translate(x,y);c.rotate(t+i);c.fillStyle=teams[i%4].color;c.fillRect(-4,-6,8,12);c.restore()}}
function drawCityOverview(t){scene(t);drawTraffic(t);drawLoot(t);drawContestants(t);header(t);hud(t);label(jokes[Math.floor(t/8)%jokes.length],800,777,17,'#e3d5ec');const stage=stageAt(t);if(stage==='intro'){roundRect(330,260,940,320,20,'#091329e8');label('WELCOME TO SNACK CITY',800,325,46,'#ffcf7b');label(t<3?'YOUR TICKET IS YOUR TEAM':String(Math.max(1,Math.ceil(6-t))),800,420,t<3?31:90,'#fff');label('LAST SNACK STANDING WINS. TRY TO REMAIN EDIBLE.',800,525,21,'#d8c1ee')}
 if(stage==='victory'){c.fillStyle='#071226e8';c.fillRect(90,145,1420,640);confetti(t);label('LAST SNACK STANDING',800,230,38,'#cbb4e6');label(teams[champion].name,800,327,98,teams[champion].color);mascot(champion,800,505+Math.sin(t*7)*8,2.3,t*9);label(teams[champion].quip,800,661,29,'#fff');label('WINNING TICKETS: CELEBRATE LIKE YOUR LUNCH IS FREE',800,727,22,'#ffe08b')}
}

const FPS_WORLD={width:27,height:17,cell(x,y){
 if(x<0||y<0||x>=27||y>=17)return 1;
 if(x===0||y===0||x===26||y===16)return 2;
 if((x<8||x>18||y<4||y>11)&&((x%4!==0)&&(y%4!==0)))return 1+((x*13+y*7)%3);
 return 0;
}};
const FPS_PANES=[{x:20,y:111,w:770,h:343},{x:810,y:111,w:770,h:343},{x:20,y:474,w:770,h:343},{x:810,y:474,w:770,h:343}];
function fpsPosition(id,t){const p=positionAt(id,t);return{x:p.x/60,y:p.y/60}}
function angleBlend(a,b,u){return a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*u}
function fpsTarget(id,t){
 const options=[0,1,2,3].filter(other=>other!==id&&alive(other,t));
 if(!options.length)return null;
 const event=encounters.find(e=>t>=e.start-3&&t<=e.end+2&&e.pair.includes(id));
 if(event){const other=event.pair.find(other=>other!==id);if(alive(other,t))return other}
 return options[(Math.floor(t/15)+id)%options.length];
}
function fpsView(id,t){
 const p=fpsPosition(id,Math.min(t,players[id].outAt)),target=fpsTarget(id,t),destination=target===null?{x:13.3,y:7.7}:fpsPosition(target,t);
 let yaw=Math.atan2(destination.y-p.y,destination.x-p.x);
 // Ease the camera after the scheduled target changes instead of snapping 180 degrees.
 const phase=t%15;
 if(phase<2&&t>=15){const before=fpsTarget(id,t-phase-.01);if(before!==null&&before!==target){const b=fpsPosition(before,t);yaw=angleBlend(Math.atan2(b.y-p.y,b.x-p.x),yaw,smooth(0,2,phase))}}
 return{id,...p,yaw,target};
}
function fpsProject(view,point,w,h,z=0){
 const dx=point.x-view.x,dy=point.y-view.y,cos=Math.cos(view.yaw),sin=Math.sin(view.yaw),depth=dx*cos+dy*sin,side=-dx*sin+dy*cos;
 if(depth<.13)return null;
 const focal=w/(2*Math.tan(.67));return{x:w/2+side/depth*focal,y:h*.48+(.64-z)*focal/depth,depth,focal};
}
function fpsGround(view,w,h){
 for(const xx of[9,12,15,18])for(let yy=3;yy<13;yy++){
  const pts=[{x:xx-.025,y:yy},{x:xx+.025,y:yy},{x:xx+.025,y:yy+.55},{x:xx-.025,y:yy+.55}].map(p=>fpsProject(view,p,w,h,0));
  if(pts.some(p=>!p))continue;c.beginPath();pts.forEach((p,i)=>i?c.lineTo(p.x,p.y):c.moveTo(p.x,p.y));c.closePath();c.fillStyle='#efd9a344';c.fill();
 }
}
function fpsWalls(view,w,h){
 const focal=w/(2*Math.tan(.67)),horizon=h*.48,columns=Math.ceil(w/3),depths=new Float32Array(columns);
 for(let col=0;col<columns;col++){
  const sx=(col+.5)*3,offset=Math.atan((sx-w/2)/focal),angle=view.yaw+offset,rx=Math.cos(angle),ry=Math.sin(angle);
  let mx=Math.floor(view.x),my=Math.floor(view.y),dx=Math.abs(1/rx),dy=Math.abs(1/ry),stepX=rx<0?-1:1,stepY=ry<0?-1:1;
  let distX=(rx<0?view.x-mx:mx+1-view.x)*dx,distY=(ry<0?view.y-my:my+1-view.y)*dy,side=0,tile=0,steps=0;
  while(!tile&&steps++<60){if(distX<distY){distX+=dx;mx+=stepX;side=0}else{distY+=dy;my+=stepY;side=1}tile=FPS_WORLD.cell(mx,my)}
  const rayDistance=side?distY-dy:distX-dx,depth=Math.max(.1,rayDistance*Math.cos(offset));depths[col]=depth;
  const height=[0,2.9,4.3,3.5][tile]||3,top=horizon-(height-.64)*focal/depth,bottom=horizon+.64*focal/depth;
  const base=tile===1?[62,88,122]:tile===2?[139,81,119]:[69,127,133],shade=Math.max(.18,1-depth/34)*(side?.70:1);
  c.fillStyle=`rgb(${base.map(v=>Math.round(v*shade)).join(',')})`;c.fillRect(col*3,top,3.5,bottom-top);
  let hit=(side?view.x+rayDistance*rx:view.y+rayDistance*ry);hit-=Math.floor(hit);
  if((hit>.16&&hit<.35)||(hit>.62&&hit<.81)){c.fillStyle=`rgba(255,220,144,${Math.max(.08,.70-depth/40)})`;for(let row=.5;row<height-.3;row+=.65){const y=horizon-(row-.64)*focal/depth;c.fillRect(col*3,y,3.5,Math.min(30,.28*focal/depth))}}
  if(hit<.025){c.fillStyle='#050d1a66';c.fillRect(col*3,top,2,bottom-top)}
 }
 return depths;
}
function fpsGun(id,w,h,t,firing){
 const kick=firing?Math.sin((t*8%1)*Math.PI)*8:0,x=w*.78+Math.sin(t*2+id)*3,y=h*.98+Math.abs(Math.sin(t*5))*3+kick,angle=Math.atan2(h*.48-y,w*.5-x);
 c.save();c.translate(x,y);c.rotate(angle);c.shadowColor='#0009';c.shadowBlur=8;
 c.fillStyle='#d7dce9';c.beginPath();c.moveTo(-65,-17);c.lineTo(0,-14);c.lineTo(15,14);c.lineTo(-75,29);c.closePath();c.fill();
 weapon(id,-53,20,1.5,false,t*3,firing);c.restore();
 const muzzle={x:x+Math.cos(angle)*136,y:y+Math.sin(angle)*136};
 if(firing){c.save();c.globalAlpha=.8;const target={x:w*.5,y:h*.48};
  if(id===2){for(let n=0;n<7;n++){const u=(t*5+n/7)%1;c.save();c.translate(muzzle.x+(target.x-muzzle.x)*u,muzzle.y+(target.y-muzzle.y)*u);c.rotate(t*12+n);roundRect(-9,-2,18,4,1,'#ffe08a');c.restore()}}
  else if(id===3){for(let n=0;n<15;n++){let u=(t*5+n/15)%1;ellipse(muzzle.x+(target.x-muzzle.x)*u,muzzle.y+(target.y-muzzle.y)*u,7+u*11,4+u*8,n%2?'#ff8a36':'#ffe68a')}}
  else{c.strokeStyle=id===0?'#ffd25c':'#ff8db5';c.lineWidth=6;c.beginPath();c.moveTo(muzzle.x,muzzle.y);c.quadraticCurveTo((muzzle.x+target.x)/2+10,(muzzle.y+target.y)/2,target.x,target.y);c.stroke();for(let n=0;n<5;n++){let u=(t*4+n/5)%1;ellipse(muzzle.x+(target.x-muzzle.x)*u,muzzle.y+(target.y-muzzle.y)*u,4,3,c.strokeStyle)}}
  star(muzzle.x,muzzle.y,13,teams[id].color);c.restore();
 }
}
function fpsIsFiring(id,t){if(t<6||t>=FINISH||!alive(id,t))return false;const e=encounters.find(e=>t>=e.start&&t<=e.end&&e.pair.includes(id));return e?Math.floor((t-e.start)*2)%2===e.pair.indexOf(id):Math.sin(t*3+id*2)>.20}
function fpsPane(id,t,frame){
 const {x,y,w,h}=frame,view=fpsView(id,t),out=!alive(id,t),firing=fpsIsFiring(id,t);
 c.save();c.beginPath();c.rect(x,y,w,h);c.clip();c.translate(x,y);
 const sky=c.createLinearGradient(0,0,0,h*.5);sky.addColorStop(0,'#4e3971');sky.addColorStop(1,'#e5a08e');c.fillStyle=sky;c.fillRect(0,0,w,h*.5);ellipse(w*.73,h*.27,21,21,'#ffd59a');
 const floor=c.createLinearGradient(0,h*.48,0,h);floor.addColorStop(0,'#343a4d');floor.addColorStop(1,'#182536');c.fillStyle=floor;c.fillRect(0,h*.48,w,h*.52);
 fpsGround(view,w,h);const depths=fpsWalls(view,w,h);
 const enemies=[0,1,2,3].filter(other=>other!==id).map(other=>({id:other,projected:fpsProject(view,fpsPosition(other,t),w,h)})).filter(e=>e.projected).sort((a,b)=>b.projected.depth-a.projected.depth);
 for(const enemy of enemies){const q=enemy.projected,other=enemy.id,ci=Math.max(0,Math.min(depths.length-1,Math.floor(q.x/3)));if(q.x< -150||q.x>w+150||q.depth>depths[ci]+.3)continue;const scale=Math.min(3.5,q.focal/q.depth*.012),ground=q.y;
  if(!alive(other,t)){roundRect(q.x-26*scale,ground-12*scale,52*scale,12*scale,3,'#596173');continue}
  ellipse(q.x,ground,24*scale,5*scale,'#0007');mascot(other,q.x,ground-56*scale,scale,t*7,other%2===1,fpsIsFiring(other,t));weapon(other,q.x,ground-56*scale,scale*.7,other%2===1,t*4,fpsIsFiring(other,t));label(teams[other].name,q.x,ground-130*scale,Math.max(10,15*scale),teams[other].color);
  if(firing&&other===view.target){c.save();c.globalAlpha=.55;foodReaction(id,q.x,ground-56*scale,scale,t);c.restore()}
 }
 const incoming=[0,1,2,3].find(other=>other!==id&&fpsIsFiring(other,t)&&fpsTarget(other,t)===id);
 if(!out&&incoming!==undefined&&(t*5%1)<.24){c.save();c.globalAlpha=.22;c.strokeStyle=teams[incoming].color;c.lineWidth=14;c.strokeRect(5,48,w-10,h-53);c.restore();for(let k=0;k<5;k++){const px=w*(.18+k*.15),py=h*(.52+Math.sin(k+t)*.12);if(incoming===2)roundRect(px,py,10,6,2,'#ffe08a99');else ellipse(px,py,5+k,3+k,teams[incoming].color+'99')}}
 if(!out){fpsGun(id,w,h,t,firing);const aimX=w*.5,aimY=h*.48;c.strokeStyle=firing?teams[id].color:'#fff';c.lineWidth=2;for(const [dx,dy] of[[-1,0],[1,0],[0,-1],[0,1]]){c.beginPath();c.moveTo(aimX+dx*7,aimY+dy*7);c.lineTo(aimX+dx*16,aimY+dy*16);c.stroke()}if(firing){c.strokeStyle='#fff';c.beginPath();c.moveTo(aimX-5,aimY-5);c.lineTo(aimX+5,aimY+5);c.moveTo(aimX+5,aimY-5);c.lineTo(aimX-5,aimY+5);c.stroke()}}
 roundRect(0,0,w,43,0,'#071226dd');label(`${id+1}  ${teams[id].name}`,15,22,23,out?'#8e95aa':teams[id].color,'left');label(`HP ${healthAt(id,t)}  •  ${out?'OUT':firing?'FIRING':'TRACKING'}`,w-15,22,16,'#fff','right');
 roundRect(12,h-31,w-24,24,4,'#071226dd');label(teams[id].move,w/2,h-19,13,teams[id].color);
 // All four minimaps use the same world and the same contestant positions.
 const mini={x:w-89,y:53,w:77,h:58};roundRect(mini.x,mini.y,mini.w,mini.h,3,'#071226bb');for(let other=0;other<4;other++){const pp=fpsPosition(other,t);ellipse(mini.x+(pp.x-8)/11*mini.w,mini.y+(pp.y-4)/8*mini.h,other===id?3.5:2.5,other===id?3.5:2.5,alive(other,t)?teams[other].color:'#555')}
 if(out){c.fillStyle='#091020bb';c.fillRect(0,43,w,h-43);label('BASTED',w/2,h*.44,58,'#ff7fa4');label('YOUR LUNCH BREAK HAS EXPIRED',w/2,h*.66,17,'#dcc5d6')}
 c.restore();c.strokeStyle=out?'#394259':teams[id].color;c.lineWidth=2;c.strokeRect(x,y,w,h);
}
let lastFreeShot=-1;
function fpsSound(t){if(!audio||!music||t<6||t>=FINISH||encounters.some(e=>t>=e.start&&t<=e.end))return;const slot=Math.floor(t/.5);if(slot===lastFreeShot)return;lastFreeShot=slot;const ids=[0,1,2,3].filter(id=>alive(id,t));if(ids.length)weaponSound(ids[slot%ids.length],audio.currentTime)}
function draw(t){
 c.fillStyle='#071226';c.fillRect(0,0,1600,900);header(t);for(let id=0;id<4;id++)fpsPane(id,t,FPS_PANES[id]);
 label(jokes[Math.floor(t/8)%jokes.length],800,848,20,'#e6cfea');label('AUTO SHOOTOUT  •  SAME ARENA, FOUR LIVE CAMERAS  •  LAST SNACK STANDING',800,882,13,'#9bacc8');
 if(t<6){roundRect(430,292,740,245,18,'#071226ed');label('FOUR-WAY SNACK SHOOTOUT',800,343,34,'#ffe08b');label(t<3?'CHECK YOUR TICKET. PICK YOUR SCREEN.':String(Math.max(1,Math.ceil(6-t))),800,420,t<3?22:75,'#fff');label('GUNS LOADED WITH EXTREMELY QUESTIONABLE GROCERIES',800,501,16,'#dbc4ed')}
 if(t>=FINISH){roundRect(395,274,810,325,18,'#071226f2');confetti(t);label('LAST SNACK STANDING',800,321,32,'#d5b8eb');label(teams[champion].name,800,414,80,teams[champion].color);label(teams[champion].quip,800,497,25,'#fff');label('WINNING TICKETS: MAKE SOME NOISE',800,554,19,'#ffe08b')}
}

const BPM=128,STEP=60/BPM/4;
function ensureSound(){if(!audio||audioBus)return;audioBus=audio.createGain();audioBus.gain.value=.7;const limiter=audio.createDynamicsCompressor();limiter.threshold.value=-18;limiter.knee.value=14;limiter.ratio.value=5;limiter.attack.value=.003;limiter.release.value=.12;audioBus.connect(limiter).connect(audio.destination);const delay=audio.createDelay(.8),feedback=audio.createGain();echoBus=audio.createGain();delay.delayTime.value=60/BPM*.75;feedback.gain.value=.23;echoBus.gain.value=.16;echoBus.connect(delay);delay.connect(feedback).connect(delay);delay.connect(audioBus);noiseBuffer=audio.createBuffer(1,audio.sampleRate*.3,audio.sampleRate);const data=noiseBuffer.getChannelData(0);let noise=seeded(43117);for(let i=0;i<data.length;i++)data[i]=noise()*2-1}
function midi(note){return 440*Math.pow(2,(note-69)/12)}
function tone(freq,time,length=.13,type='triangle',gain=.05,slide=0){if(!audio||!music)return;ensureSound();const o=audio.createOscillator(),g=audio.createGain(),filter=audio.createBiquadFilter();o.type=type;o.frequency.setValueAtTime(freq,time);if(slide)o.frequency.exponentialRampToValueAtTime(slide,time+length);filter.type='lowpass';filter.frequency.setValueAtTime(type==='sawtooth'?2400:6000,time);if(type==='sawtooth')filter.frequency.exponentialRampToValueAtTime(450,time+length);g.gain.setValueAtTime(.0001,time);g.gain.exponentialRampToValueAtTime(gain,time+.008);g.gain.exponentialRampToValueAtTime(.0001,time+length);o.connect(filter).connect(g);g.connect(audioBus);if(freq>200)g.connect(echoBus);o.start(time);o.stop(time+length+.02)}
function drum(kind,time,volume=1){if(!audio||!music)return;ensureSound();if(kind==='kick'){tone(155,time,.22,'sine',.30*volume,43);return}const src=audio.createBufferSource(),g=audio.createGain(),filter=audio.createBiquadFilter();src.buffer=noiseBuffer;filter.type='highpass';filter.frequency.value=kind==='hat'?8000:1400;const duration=kind==='hat'?.045:.16;g.gain.setValueAtTime(kind==='hat'?.036*volume:.12*volume,time);g.gain.exponentialRampToValueAtTime(.0001,time+duration);src.connect(filter).connect(g).connect(audioBus);src.start(time);src.stop(time+duration+.01);if(kind==='clap')tone(190,time,.09,'triangle',.055*volume)}
function playPopStep(index,time,mode='race'){
 const step=index%16,bar=Math.floor(index/16),root=[48,43,45,41][bar%4],minor=bar%4===2,third=minor?3:4;
 if(step%4===0)drum('kick',time,mode==='battle'?1.1:1);
 if(step===4||step===12){drum('clap',time);drum('clap',time+.012,.35)}
 if(step%2===0)drum('hat',time,step%4===2?1.4:.7);if(mode==='battle'&&step%2)drum('hat',time,.4);
 if([0,3,6,8,11,14].includes(step)){tone(midi(root-12),time,STEP*1.45,'sine',.15);tone(midi(root),time,STEP*.8,'triangle',.033)}
 if([2,6,10,14].includes(step))for(const note of[root+12,root+12+third,root+19])tone(midi(note),time,STEP*1.55,'sawtooth',.021);
 const hook=[76,79,81,79,76,-1,74,72,74,76,79,-1,76,74,72,-1,76,79,84,81,79,76,74,-1,72,74,76,79,76,74,72,-1];
 if(step%2===0){let note=hook[Math.floor(index/2)%hook.length];if(note>=0){if(mode==='battle')note+=bar%2?12:0;tone(midi(note),time,STEP*1.8,'triangle',.075);tone(midi(note+12),time,STEP*.65,'sine',.012)}}
 if(step===15&&bar%4===3)tone(midi(84),time,.25,'sine',.018,midi(72));
 if(mode==='victory'&&step%4===0)for(const note of[72,76,79])tone(midi(note),time,.32,'triangle',.028);
}
function weaponSound(id,time){
 if(id===0){tone(180,time,.3,'triangle',.065,70);tone(95,time+.09,.18,'sine',.11,50)}
 if(id===1){for(let i=0;i<4;i++)tone(460+i*90,time+i*.045,.10,'sine',.045,180+i*30)}
 if(id===2){for(let i=0;i<3;i++){drum('hat',time+i*.07,1.3);tone(230+i*80,time+i*.07,.055,'triangle',.04,100)}}
 if(id===3){drum('clap',time,.45);drum('hat',time+.05,1.8);tone(90,time,.45,'sawtooth',.065,40)}
}


function audioPump(){if(customMusic||!audio||!music||!running||paused||finished)return;ensureSound();const now=audio.currentTime;if(nextBeat<now-.3)nextBeat=now;while(nextBeat<now+.12){playPopStep(beat++,nextBeat,stageAt(elapsed));nextBeat+=STEP}}
setInterval(audioPump,90);
function tick(now){if(running&&!paused){elapsed=Math.max(0,Math.min(DURATION,(now-startTime)/1000));if(elapsed>=DURATION){running=false;finished=true;if(customMusic)customMusic.pause();$('again').hidden=false;$('pause').disabled=true}const e=encounters.find(e=>elapsed>=e.start&&elapsed<=e.end),slot=e?e.round+':'+Math.floor((elapsed-e.start)/.9):'';if(slot&&slot!==lastFxSlot&&audio&&music){weaponSound(e.pair[Math.floor((elapsed-e.start)/.9)%2],audio.currentTime);lastFxSlot=slot}}if(running&&!paused)fpsSound(elapsed);draw(elapsed);requestAnimationFrame(tick)}
function start(){if(running||finished)return;try{if(!audio)audio=new(window.AudioContext||window.webkitAudioContext)();audio.resume().catch(()=>{})}catch(error){console.warn(error)}$('lobby').hidden=true;running=true;startTime=performance.now();$('pause').disabled=false;nextBeat=audio?audio.currentTime:0;syncCustomMusic()}
function pause(){if(!running)return;paused=!paused;if(paused)pauseTime=performance.now();else startTime+=performance.now()-pauseTime;$('pauseLabel').hidden=!paused;$('pause').textContent=paused?'Resume':'Pause';syncCustomMusic()}
function toggleMusic(){music=!music;$('mute').textContent=`Music: ${music?'ON':'OFF'}`;if(music&&audio){audio.resume();nextBeat=audio.currentTime}syncCustomMusic()}
async function full(){try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch(error){console.warn(error)}}
function syncCustomMusic(){
 if(!customMusic)return;
 if(!running||paused||!music||finished){customMusic.pause();return}
 customMusic.play().catch(error=>{console.warn('Selected audio could not play:',error);$('musicStatus').textContent='Audio could not play. Choose another file or use the built-in soundtrack.'});
}
function chooseSoundtrack(file){
 if(!file)return;
 if(customMusic){customMusic.pause();customMusic.src=''}
 if(customUrl)URL.revokeObjectURL(customUrl);
 customUrl=URL.createObjectURL(file);customMusic=new Audio(customUrl);customMusic.loop=true;customMusic.volume=.45;
 customMusic.onerror=()=>{$('musicStatus').textContent='Unsupported audio file. Using built-in pop.';customMusic.pause();customMusic=null;nextBeat=audio?audio.currentTime:0};
 $('musicStatus').textContent='Soundtrack: '+file.name+' (local playback only)';
 $('chooseMusic').textContent='Change music file';syncCustomMusic();
}

$('chooseMusic').onclick=()=>$('musicFile').click();$('musicFile').onchange=e=>chooseSoundtrack(e.target.files[0]);$('start').onclick=start;$('pause').onclick=pause;$('mute').onclick=toggleMusic;$('full').onclick=full;$('print').onclick=()=>window.print();$('shuffle').onclick=assignTickets;$('again').onclick=()=>{newShow();$('lobby').hidden=false};
document.addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();$('lobby').hidden?pause():start()}if(e.key.toLowerCase()==='f')full();if(e.key.toLowerCase()==='m')toggleMusic()});
assignTickets();newShow();requestAnimationFrame(tick);
if(new URLSearchParams(location.search).has('test'))window.royaleTest={seek(t){elapsed=Math.max(0,Math.min(DURATION,t));startTime=performance.now()-elapsed*1000;draw(elapsed)},snapshot(){return{elapsed,mode:"four-way first-person",views:[0,1,2,3].map(id=>({...fpsView(id,elapsed),firing:fpsIsFiring(id,elapsed),gun:teams[id].move})),duration:DURATION,stage:stageAt(elapsed),champion,rank:rank.slice(),running,paused,encounters:encounters.map(e=>({...e})),players:players.map(p=>({id:p.id,alive:alive(p.id,elapsed),health:healthAt(p.id,elapsed),outAt:Number.isFinite(p.outAt)?p.outAt:null,position:positionAt(p.id,elapsed)})),tickets:ticketTeams.slice(),customAudio:customMusic?{paused:customMusic.paused,loop:customMusic.loop}:null}},newShow};
</script></body></html>'''
def build_page() -> str:
    """Return the standalone three-minute four-view first-person show."""
    return HTML


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optional standalone HTML destination.")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    output = args.output or Path(tempfile.mkdtemp(prefix="snack-city-")) / "snack_city.html"
    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_page(), encoding="utf-8")
    print(f"Snack City Shootout: {output}")
    print("Print tickets, pick your music if desired, then click LET THE NONSENSE BEGIN.")
    print("Three minutes. Space pauses. F opens fullscreen. M toggles music.")
    if not args.no_browser and not webbrowser.open(output.as_uri()):
        print("Open the HTML file above in your browser.")


if __name__ == "__main__":
    main()

// Made from ../control.html by ../make_page.py: change that file, not this one.
#pragma once
const char PAGE[] = R"HTML(<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Submarine</title>
<style>
:root{--bg:#eef3f5;--card:#fff;--ink:#14252e;--dim:#566a75;--line:#cbd7dc;--acc:#00687d;--warn:#b3261e}
@media(prefers-color-scheme:dark){:root{--bg:#0d1a20;--card:#152730;--ink:#e6eff2;--dim:#9db1ba;--line:#2c434e;--acc:#4fc3dc;--warn:#ff8a80}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 system-ui,"Segoe UI",sans-serif}
main{max-width:860px;margin:auto;padding:16px;display:grid;gap:12px;grid-template-columns:1fr 1fr}
section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;min-width:0}
.wide{grid-column:1/-1}
h2{font-size:18px;margin:0 0 8px;display:flex;justify-content:space-between;gap:8px}
h2 b,.num{font-variant-numeric:tabular-nums}
#bar{display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap}
#link{font-weight:700;font-size:18px}#link.bad{color:var(--warn)}
button{font:inherit;font-weight:600;color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:10px 6px;min-height:48px;cursor:pointer;user-select:none}
button:hover{border-color:var(--acc)}button:focus-visible,input:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
button.on{background:var(--acc);color:var(--card);border-color:var(--acc)}button:disabled,input:disabled{opacity:.45;cursor:default}
[data-run]{touch-action:none}
kbd{font:600 13px ui-monospace,Consolas,monospace;border:1px solid currentColor;border-radius:4px;padding:0 5px;margin-left:6px;opacity:.75}
.row{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:8px;margin-top:8px}
input[type=range]{width:100%;height:36px;accent-color:var(--acc);display:block}
.dim{color:var(--dim);font-size:14px;margin-top:8px}
#stop{width:100%;background:var(--warn);border-color:var(--warn);color:var(--card);font-size:20px;min-height:64px}
label.rev{display:block;margin-top:10px;color:var(--dim)}
@media(max-width:620px){main{grid-template-columns:1fr}}
</style></head><body><main>
<section class="wide" id="bar"><span id="link" class="bad" role="status">Connecting…</span><span class="num">Power on for <b id="time">0:00</b></span><button id="take" hidden>Drive from this window</button></section>
<section class="wide"><button id="stop">STOP ALL MOTORS<kbd>Space</kbd></button></section>
<section class="wide"><h2>Propeller <b id="propv"></b></h2>
<input type="range" id="prop" min="-100" max="100" step="5" value="0" aria-label="Propeller power">
<div class="row"><button data-set="prop,-100">-100</button><button data-set="prop,-50">-50</button><button data-set="prop,0">0</button><button data-set="prop,50">50</button><button data-set="prop,100">100</button></div>
<div class="dim">It keeps running at what you set.<kbd>W</kbd> faster forward<kbd>S</kbd> slower, then backward</div>
<label class="rev"><input type="checkbox" data-swap="4"> Reversed</label></section>
<section class="wide"><h2>Servo <b id="servov"></b></h2>
<input type="range" id="servo" min="-90" max="90" step="5" value="0" aria-label="Servo angle">
<div class="row"><button data-set="servo,-90">-90°</button><button data-set="servo,-45">-45°</button><button data-set="servo,0">0°</button><button data-set="servo,45">45°</button><button data-set="servo,90">90°</button></div>
<div class="dim"><kbd>A</kbd> left<kbd>D</kbd> right<kbd>Q</kbd> middle. If it buzzes and doesn't move, it is pushing against its end: turn it back.</div>
<label class="rev"><input type="checkbox" data-swap="8"> Reversed</label></section>
<section><h2>Port N20 <b id="portv"></b></h2>
<div class="row"><button data-run="0,-1">Out<kbd>R</kbd></button><button data-run="0,1">In<kbd>F</kbd></button></div>
<label class="rev"><input type="checkbox" data-swap="1"> Reversed</label></section>
<section><h2>Starboard N20 <b id="stbdv"></b></h2>
<div class="row"><button data-run="1,-1">Out<kbd>T</kbd></button><button data-run="1,1">In<kbd>G</kbd></button></div>
<label class="rev"><input type="checkbox" data-swap="2"> Reversed</label></section>
<section class="wide"><h2>Both N20 together</h2>
<div class="row"><button data-run="2,-1">Both out<kbd>Y</kbd></button><button data-run="2,1">Both in<kbd>H</kbd></button></div>
<h2 style="margin-top:14px">N20 power <b id="powv"></b></h2>
<input type="range" id="pow" min="20" max="100" step="5" value="70" aria-label="N20 power">
<div class="dim">They run while you hold a button. Nothing stops them at the end of the syringe, so let go before it.</div></section>
</main><script>
const $=id=>document.getElementById(id),all=q=>[...document.querySelectorAll(q)];
const HOST=location.protocol==='file:'?'192.168.4.1':location.host;
const held=new Set();let ws,st=null,seen=0,busy=false;            // held: "tank,direction" of every pressed button and key
const send=m=>{if(ws&&ws.readyState===1)ws.send(m)};
const linked=()=>!!(ws&&ws.readyState===1&&st);
const set=(id,v)=>{$(id).value=v;show()};
const stop=()=>{held.clear();set('prop',0)};
function open(){
  st=null;ws=new WebSocket('ws://'+HOST+'/ws');const me=ws;
  ws.onopen=()=>{seen=Date.now();send('H')};
  ws.onmessage=e=>{
    seen=Date.now();
    if(e.data==='BUSY'){busy=true;stop();me.close();return}
    const first=!st;st=JSON.parse(e.data);
    if(first)$('servo').value=st.servo;                            // start from where the servo is, so it doesn't jump
    show();
  };
  ws.onclose=()=>{if(ws===me){ws=null;stop();if(!busy)setTimeout(open,700)}};
}
const n20=i=>{let d=0;for(const h of held){const[t,s]=h.split(',').map(Number);if(t===i||t===2)d+=s}return Math.sign(d)*$('pow').value};
setInterval(()=>{
  if(!ws)return;
  if(Date.now()-seen>2000&&seen){ws.close();if(ws.readyState===2)ws.onclose();return}
  if(!linked()||ws.bufferedAmount)return;                          // never queue old commands
  send(`C ${$('servo').value} ${$('prop').value} ${n20(0)} ${n20(1)}`);
},100);
setInterval(show,500);
function show(){
  const ok=linked()&&Date.now()-seen<1000,now=(k,u)=>ok?' (now '+st[k]+u+')':'';
  $('link').textContent=busy?'Another window is driving':ok?'Connected':'NO CONNECTION: the motors stop by themselves';
  $('link').className=ok&&!busy?'':'bad';$('take').hidden=!busy;
  all('[data-set],[data-run],[data-swap],#prop,#servo,#pow').forEach(b=>b.disabled=!ok);
  $('propv').textContent=$('prop').value+' %'+now('prop',' %');$('servov').textContent=$('servo').value+'°'+now('servo','°');
  $('powv').textContent=$('pow').value+' %';
  for(const k of['port','stbd'])$(k+'v').textContent=ok?st[k]+' %':'';
  all('[data-run]').forEach(b=>b.classList.toggle('on',held.has(b.dataset.run)));
  if(!st)return;
  $('time').textContent=Math.floor(st.up/60)+':'+String(st.up%60).padStart(2,'0');
  all('[data-swap]').forEach(c=>c.checked=!!(st.swap&c.dataset.swap));
}
const run={KeyR:'0,-1',KeyF:'0,1',KeyT:'1,-1',KeyG:'1,1',KeyY:'2,-1',KeyH:'2,1'};
const step={KeyW:['prop',10],KeyS:['prop',-10],KeyA:['servo',-10],KeyD:['servo',10]};
addEventListener('keydown',e=>{
  if(e.ctrlKey||e.altKey||e.metaKey)return;
  const c=e.code;
  if(c==='Space')stop();
  else if(!linked())return;
  else if(run[c]){if(!e.repeat){held.add(run[c]);show()}}          // after a stop the key must be pressed again
  else if(step[c])set(step[c][0],+$(step[c][0]).value+step[c][1]);
  else if(c==='KeyQ')set('servo',0);
  else return;
  e.preventDefault();
});
addEventListener('keyup',e=>{if(run[e.code]){held.delete(run[e.code]);show()}if(e.code==='Space')e.preventDefault()});
addEventListener('blur',()=>{held.clear();show()});
document.addEventListener('visibilitychange',()=>document.hidden&&stop());
all('[data-run]').forEach(b=>{
  const off=()=>{held.delete(b.dataset.run);show()};
  b.onpointerdown=e=>{if(e.button)return;b.setPointerCapture(e.pointerId);held.add(b.dataset.run);show()};
  b.onpointerup=b.onpointercancel=b.onlostpointercapture=off;b.oncontextmenu=e=>e.preventDefault();
});
all('[data-set]').forEach(b=>b.onclick=()=>{const[id,v]=b.dataset.set.split(',');set(id,v)});
all('[data-swap]').forEach(c=>c.onchange=()=>send('W '+(st.swap^c.dataset.swap)));
all('input[type=range]').forEach(r=>r.oninput=show);
$('stop').onclick=stop;$('take').onclick=()=>{busy=false;open()};
open();
</script></body></html>
)HTML";

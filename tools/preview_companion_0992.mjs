// Render the unchanged popup markup/CSS with explicit visual fixtures only.
// These captures are layout evidence, never evidence of a connected downloader.
import fs from 'node:fs';import path from 'node:path';import http from 'node:http';import {spawn} from 'node:child_process';
const base=path.resolve('data/companion-0992/visual-final');fs.mkdirSync(base,{recursive:true});
const source=path.resolve('companion/extension');
const server=http.createServer((req,res)=>{
 const u=new URL(req.url,'http://localhost');if(u.pathname==='/'){
 let html=fs.readFileSync(path.join(source,'popup.html'),'utf8').replace('<script src="popup.js" type="module"></script>','');
 html=html.replace('</body>',`<script type="module">
 window.chrome={i18n:{getUILanguage:()=>${JSON.stringify(u.searchParams.get('lang')||'pt-BR')}}};
 const {t}=await import('./messages.js');const $=id=>document.getElementById(id);
 for(const n of document.querySelectorAll('[data-i18n]'))n.textContent=t(n.dataset.i18n);
 $('connection').textContent='Prévia local';$('title').textContent='Um vídeo de teste com título completo para verificar leitura e espaçamento';$('url').value='https://www.youtube.com/watch?v=abcdefghijk';
 const mode=${JSON.stringify(u.searchParams.get('state')||'before')};const state=mode.startsWith('completed')?'completed':mode;
 if(mode.includes('list')||mode.includes('mix')){$('scope').hidden=false;$('result').textContent=t('accepted');}
 if(mode.includes('mix')){$('source-hint').textContent=t('mixLimit');$('scope-playlist').disabled=true;}
 if(state!=='before'){$('task').hidden=false;$('task-title').textContent='Um vídeo de teste com título completo para verificar leitura';$('task-source').textContent='YouTube';$('state').textContent=t(state);$('task').dataset.state=state;
 $('metadata').textContent='MP4 · 1080p · 12,3 MB';$('progress-row').hidden=state==='completed';$('progress').value=37;$('percent').textContent='37%';
 for(const id of state==='completed'?['play','reveal','redownload']:['cancel'])$(id).hidden=false;}
 $('pending').textContent=t('pending')+'2';document.documentElement.dataset.ready='1';
 </script></body>`);res.setHeader('Content-Type','text/html; charset=utf-8');res.end(html);return;
 }const name=path.basename(u.pathname);const file=path.join(source,name);if(!fs.existsSync(file)){res.writeHead(404);res.end();return;}
 res.setHeader('Content-Type',name.endsWith('.css')?'text/css':name.endsWith('.js')?'text/javascript':name.endsWith('.svg')?'image/svg+xml':'image/png');res.end(fs.readFileSync(file));});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const browser='C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe';const profile=path.join(base,'profile-'+Date.now());
const proc=spawn(browser,['--user-data-dir='+profile,'--remote-debugging-port=0','--no-first-run','--no-default-browser-check','about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));async function until(f){for(let i=0;i<100;i++){try{const v=await f();if(v)return v;}catch{}await sleep(100);}throw Error('Preview timeout');}
const ports=await until(()=>fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/));
const ws=new WebSocket('ws://127.0.0.1:'+ports[0]+ports[1]);await new Promise(r=>ws.onopen=r);let next=0;const pending=new Map();
ws.onmessage=e=>{const m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}};
const call=(method,params={},sessionId)=>new Promise((resolve,reject)=>{const id=++next;pending.set(id,m=>m.error?reject(Error(JSON.stringify(m.error))):resolve(m.result));ws.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));});
let sid;const evaluate=async expression=>(await call('Runtime.evaluate',{expression,returnByValue:true},sid)).result.value;
const report={passed:false,visual_fixtures_only:true,layouts:[]};
try{
 const target=await call('Target.createTarget',{url:'about:blank'});sid=(await call('Target.attachToTarget',{targetId:target.targetId,flatten:true})).sessionId;
 await call('Emulation.setDeviceMetricsOverride',{width:380,height:600,deviceScaleFactor:1,mobile:false},sid);
 for(const language of ['pt-BR','en','es','de'])for(const state of ['before','downloading','completed','completed-list','completed-mix']){
  await call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?lang=${language}&state=${state}`},sid);await until(()=>evaluate("document.documentElement.dataset.ready==='1'"));
  const metrics=await evaluate("({height:document.body.scrollHeight,width:document.documentElement.scrollWidth,buttons:[...document.querySelectorAll('#task-actions button:not([hidden])')].map(n=>n.id),retry:!!document.getElementById('retry'),details:!!document.getElementById('details')})");
  if(metrics.height>600||metrics.width>380||metrics.retry||metrics.details)throw Error(JSON.stringify({language,state,...metrics}));
  if(state.startsWith('completed')&&metrics.buttons.join()!=='play,reveal,redownload')throw Error('Result action order');
  report.layouts.push({language,state,...metrics});
  if(language==='pt-BR'||state==='completed'){const shot=await call('Page.captureScreenshot',{format:'png'},sid);fs.writeFileSync(path.join(base,language+'-'+state+'.png'),Buffer.from(shot.data,'base64'));}
 }
 // Accessibility: at high zoom/small height the entire content must remain reachable.
 await call('Emulation.setDeviceMetricsOverride',{width:250,height:300,deviceScaleFactor:1,mobile:false},sid);
 report.small_window=await evaluate('({content:document.documentElement.scrollHeight,viewport:innerHeight,overflow:getComputedStyle(document.documentElement).overflowY})');
 if(report.small_window.content<=report.small_window.viewport||report.small_window.overflow==='hidden')throw Error('Accessible scrolling lost');
 report.passed=true;
}catch(error){report.error=error.stack;}finally{await call('Browser.close').catch(()=>{});ws.close();server.closeAllConnections();server.close();fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));}
process.exitCode=report.passed?0:1;

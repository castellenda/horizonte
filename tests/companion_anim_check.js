// r6 revisão: Companion animation states in a real Chromium, fed by simulated Horizonte replies.
const {chromium}=require('playwright');const path=require('path'),http=require('http'),fs=require('fs');
const ext=process.argv[2];
const fail=m=>{console.log('FAIL',m);process.exitCode=1;};
(async()=>{
 const srv=http.createServer((q,r)=>{const f=path.join(ext,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end();}r.writeHead(200,{'Content-Type':f.endsWith('.js')?'text/javascript':f.endsWith('.css')?'text/css':f.endsWith('.svg')?'image/svg+xml':'text/html'});r.end(d);});}).listen(0);
 const b=await chromium.launch();
 for(const reduced of [false,true]){
  const p=await b.newPage({viewport:{width:380,height:560},reducedMotion:reduced?'reduce':'no-preference'});
  await p.addInitScript(()=>{
   window.__task={id:'t1',title:'x',state:'downloading',percent:40,actions:['cancel']};const ev={addListener(){}};window.__sent=[];
   window.chrome={i18n:{getUILanguage:()=>'pt-BR'},runtime:{connect:()=>({onDisconnect:ev,postMessage(){}}),sendMessage:async m=>{window.__sent.push(m);return {ok:true,connected:true,pending:0,task:window.__task};}},
    storage:{local:{get:async()=>({lastTask:{id:'t1',source:'youtube.com'},selectedActivity:'download'}),set:async()=>{}}},
    tabs:{onActivated:ev,onUpdated:ev,query:async()=>[{id:1,url:'https://www.youtube.com/watch?v=abc123',title:'t'}]},
    windows:{onFocusChanged:ev,getCurrent:async()=>({id:1,type:'popup'}),getLastFocused:async()=>({id:2,type:'normal'})}};});
  p.on('pageerror',e=>fail(e.message));
  await p.goto(`http://127.0.0.1:${srv.address().port}/popup.html`);await p.waitForTimeout(700);
  const st=()=>p.evaluate(()=>{const c=document.getElementById('task'),a=getComputedStyle(c,'::after'),f=getComputedStyle(c,'::before');return {anim:c.dataset.anim,sweep:c.classList.contains('sweep'),fill:c.style.getPropertyValue('--fill'),after:a.animationName,afterOp:a.opacity,before:f.animationName,beforeOp:f.opacity,afterBg:a.backgroundColor+' '+a.backgroundImage};});
  // v1.0.3 (option A): one line on the bottom edge. Real percent = the line fills; no number = a light glides on it.
  let s=await st();if(s.anim!=='fill'||s.fill!=='0.4'||s.afterOp!=='1'||s.beforeOp!=='0')fail('fill '+JSON.stringify(s));
  await p.evaluate(()=>{window.__task.percent=null;});await p.waitForTimeout(1700);s=await st();
  if(s.anim!=='strip'||s.fill!=='0'||s.beforeOp!=='1')fail('unknown percent glides, never an invented fill '+JSON.stringify(s));
  await p.evaluate(()=>{window.__task.state='processing';});await p.waitForTimeout(1700);s=await st();
  if(s.anim!=='strip'||s.before!==(reduced?'none':'glide'))fail('a download being cut/processed glides on the line '+JSON.stringify(s));
  await p.evaluate(()=>{window.__task.state='finishing';window.__task.filled=true;});await p.waitForTimeout(1700);s=await st();
  if(s.anim!=='fill'||s.fill!=='1'||s.beforeOp!=='0')fail('finishing keeps the full line, nothing moving '+JSON.stringify(s));
  await p.evaluate(()=>{delete window.__task.filled;window.__task.state='processing';});
  await p.evaluate(()=>{chrome.storage.local.get=async()=>({lastTask:{id:'t1',source:'youtube.com'},lastTranscription:{id:'t1',source:'youtube.com'},selectedActivity:'transcription'});});
  await p.waitForTimeout(1700);s=await st();
  if(s.anim!=='strip'||s.before!==(reduced?'none':'glide'))fail('transcription processing = the same gliding line '+JSON.stringify(s));
  await p.evaluate(()=>{window.__task.state='failed';window.__task.error='TRANSCRIPTION_FAILED';});await p.waitForTimeout(1700);s=await st();
  if(s.anim!==''||s.sweep||s.beforeOp!=='0'||s.afterOp!=='1'||!/rgb\(255, 107, 107\)|rgb\(198, 40, 40\)/.test(s.afterBg))fail('failed = a still red line '+JSON.stringify(s));
  await p.evaluate(()=>{chrome.storage.local.get=async()=>({lastTask:{id:'t1',source:'youtube.com'},selectedActivity:'download'});window.__task.state='downloading';window.__task.percent=90;delete window.__task.error;});await p.waitForTimeout(4500);   // terminal states poll every 4 s
  await p.evaluate(()=>{window.__task.state='completed';window.__task.percent=100;});await p.waitForTimeout(1700);s=await st();
  if(!s.sweep||s.beforeOp!=='0')fail('a watched completion flashes the line once '+JSON.stringify(s));
  await p.evaluate(()=>{window.__task={id:'t2',title:'y',state:'completed',percent:100,actions:[]};});
  await p.evaluate(()=>chrome.storage.local.get=async()=>({lastTask:{id:'t2',source:'youtube.com'},selectedActivity:'download'}));
  await p.waitForTimeout(4500);s=await st();if(s.sweep)fail('an already finished task must not celebrate '+JSON.stringify(s));
  await p.close();
 }
 await b.close();srv.close();console.log(process.exitCode?'':'OK');
})();

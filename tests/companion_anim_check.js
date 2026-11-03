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
  const st=()=>p.evaluate(()=>{const c=document.getElementById('task'),a=getComputedStyle(c,'::after'),f=getComputedStyle(c,'::before');return {anim:c.dataset.anim,sweep:c.classList.contains('sweep'),fill:c.style.getPropertyValue('--fill'),after:a.animationName,afterOp:a.opacity,beforeOp:f.opacity};});
  let s=await st();if(s.anim!=='fill'||s.fill!=='0.4'||s.beforeOp!=='1')fail('fill '+JSON.stringify(s));
  await p.evaluate(()=>{window.__task.percent=null;});await p.waitForTimeout(1700);s=await st();if(s.anim!==''||s.beforeOp!=='0')fail('unknown percent must not fill '+JSON.stringify(s));
  await p.evaluate(()=>{window.__task.state='processing';});await p.waitForTimeout(1700);s=await st();
  if(s.anim!=='strip'||s.after!==(reduced?'none':'strip'))fail('a download being cut/processed shows the bottom strip '+JSON.stringify(s));
  await p.evaluate(()=>{window.__task.state='finishing';window.__task.filled=true;});await p.waitForTimeout(1700);s=await st();
  if(s.anim!=='fill'||s.fill!=='1'||s.afterOp!=='0')fail('finishing keeps the full green fill, nothing moving '+JSON.stringify(s));
  await p.evaluate(()=>{delete window.__task.filled;window.__task.state='processing';});
  await p.evaluate(()=>{chrome.storage.local.get=async()=>({lastTask:{id:'t1',source:'youtube.com'},lastTranscription:{id:'t1',source:'youtube.com'},selectedActivity:'transcription'});});
  await p.waitForTimeout(1700);s=await st();
  if(s.anim!=='strip'||s.after!==(reduced?'none':'strip'))fail('transcription processing = bottom strip '+JSON.stringify(s));
  await p.evaluate(()=>{window.__task.state='failed';window.__task.error='TRANSCRIPTION_FAILED';});await p.waitForTimeout(1700);s=await st();
  if(s.anim!==''||s.sweep||s.afterOp!=='0')fail('failed must stop everything '+JSON.stringify(s));
  await p.evaluate(()=>{window.__task={id:'t2',title:'y',state:'completed',percent:100,actions:[]};});
  await p.evaluate(()=>chrome.storage.local.get=async()=>({lastTask:{id:'t2',source:'youtube.com'},selectedActivity:'download'}));
  await p.waitForTimeout(1700);s=await st();if(s.sweep)fail('an already finished task must not celebrate '+JSON.stringify(s));
  await p.close();
 }
 await b.close();srv.close();console.log(process.exitCode?'':'OK');
})();

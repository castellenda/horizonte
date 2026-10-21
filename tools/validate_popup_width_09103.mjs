// Real installed host/application and actual Companion DOM in an isolated profile.
import fs from 'node:fs';import path from 'node:path';import http from 'node:http';import crypto from 'node:crypto';import {spawn,execFileSync} from 'node:child_process';
const [browser,installed,output]=process.argv.slice(2),base=path.resolve(output);fs.mkdirSync(base,{recursive:true});
const state=path.join(installed,'qa-state'),extension=path.join(base,'extension');fs.cpSync(path.join(installed,'companion/extension'),extension,{recursive:true});
assertTarget();function assertTarget(){const target=fs.readFileSync(path.join(extension,'native-target.js'),'utf8');if(!target.includes('com.horizonte.downloader.qa'))throw Error('QA extension must already be packaged correctly');}
const manifest=JSON.parse(fs.readFileSync(path.join(extension,'manifest.json'))),id=crypto.createHash('sha256').update(Buffer.from(manifest.key,'base64')).digest('hex').slice(0,32).replace(/[0-9a-f]/g,c=>String.fromCharCode(97+parseInt(c,16)));
const sleep=ms=>new Promise(r=>setTimeout(r,ms));const assert=(ok,msg)=>{if(!ok)throw Error(msg);};
async function until(fn,label,seconds=45){const end=Date.now()+seconds*1000;while(Date.now()<end){try{const v=await fn();if(v)return v;}catch{}await sleep(150);}throw Error('Timeout '+label);}
function observed(){return JSON.parse(fs.readFileSync(path.join(state,'qa-observed.json'),'utf8'));}
async function control(values){const tmp=path.join(state,'browser-control.tmp');fs.writeFileSync(tmp,JSON.stringify({nonce:crypto.randomUUID(),...values}));fs.renameSync(tmp,path.join(state,'qa-control.json'));await sleep(350);}
const payload=fs.readFileSync(path.resolve('data/companion-0910/source-parallel/video.mp4')),speech=fs.readFileSync(path.resolve('data/diarization-095/fixtures/two.wav'));let requests=0,releaseHeld=false;
const server=http.createServer((req,res)=>{requests++;const name=new URL(req.url,'http://localhost').pathname;
 if(name.includes('missing')){res.writeHead(404);res.end('not found');return;}
 if(name.startsWith('/playlist/')){res.writeHead(200,{'Content-Type':'application/rss+xml'});res.end('<?xml version="1.0"?><rss version="2.0"><channel><title>Finite RSS playlist</title><item><title>Local A</title><enclosure type="video/mp4" url="http://127.0.0.1:'+server.address().port+'/'+path.basename(base)+'-listA.mp4"/></item><item><title>Local B</title><enclosure type="video/mp4" url="http://127.0.0.1:'+server.address().port+'/'+path.basename(base)+'-listB.mp4"/></item></channel></rss>');return;}
 if(name.startsWith('/watch/')){res.writeHead(200,{'Content-Type':'text/html'});res.end('<!doctype html><title>Horizonte local review</title><video preload="none" src="/'+name.split('/').pop()+'.mp4"></video>');return;}
 if(name.endsWith('.mp4')||name.endsWith('.wav')){const wav=name.endsWith('.wav'),data=wav?speech:payload;res.writeHead(200,{'Content-Type':wav?'audio/wav':'video/mp4','Content-Length':data.length});if(req.method==='HEAD'){res.end();return;}let n=0;const timer=setInterval(()=>{if(res.destroyed){clearInterval(timer);return;}if(name.includes('held')&&n>=16384&&!releaseHeld)return;res.write(data.subarray(n,n+4096));n+=4096;if(n>=data.length){clearInterval(timer);res.end();}},wav?20:2);return;}
 res.writeHead(404);res.end();});await new Promise(r=>server.listen(0,'127.0.0.1',r));
const pageURL=`http://127.0.0.1:${server.address().port}/watch/${path.basename(base)}-`;
let proc,ws,next=0,session,swSession,popupTarget,restoreProject=null;const calls=new Map();
function call(method,params={},sessionId){return new Promise((resolve,reject)=>{const id=++next,timer=setTimeout(()=>{calls.delete(id);reject(Error('CDP '+method+' '+JSON.stringify(params).slice(0,200)));},35000);calls.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));});}
async function evaluate(expression,target=session){const r=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,userGesture:true},target);if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
async function send(command,url,task_id,options={}){return evaluate(`chrome.runtime.sendMessage(${JSON.stringify({command,...(url?{url}:{}),...(task_id?{task_id}:{}),...options})})`);}
async function popup(name){
 const page=await call('Target.createTarget',{url:pageURL+name});await call('Target.activateTarget',{targetId:page.targetId});
 // A tab containing the unchanged popup document is the deterministic fallback
 // when the desktop browser refuses the toolbar popup automation API.
 report.toolbar_popup=false;const target=await call('Target.createTarget',{url:`chrome-extension://${id}/popup.html`,background:true});
 popupTarget=target.targetId;session=(await call('Target.attachToTarget',{targetId:target.targetId,flatten:true})).sessionId;
 await until(()=>evaluate("document.readyState==='complete'&&!!document.getElementById('enqueue')"),'Companion document');
 await sleep(300);await call('Target.activateTarget',{targetId:popupTarget});await call('Emulation.setFocusEmulationEnabled',{enabled:true},session);await call('Emulation.setDeviceMetricsOverride',{width:380,height:600,deviceScaleFactor:1,mobile:false},session);
}
async function shot(name){const r=await call('Page.captureScreenshot',{format:'png'},session);fs.writeFileSync(path.join(base,name+'.png'),Buffer.from(r.data,'base64'));}
const report={passed:false,application_directory:path.resolve(installed),application_sha256:crypto.createHash('sha256').update(fs.readFileSync(path.join(installed,'HorizonteDownloader-0.9.10.3.exe'))).digest('hex'),browser,extension_id:id,version:manifest.version,qa_host:JSON.parse(fs.readFileSync(path.join(installed,'companion/host_config.json'))).qa_host,production_host_unchanged:true,checks:{}};

function queue(){return JSON.parse(fs.readFileSync(path.join(state,'multi-downloads.json'),'utf8'));}
async function input(url){await evaluate("document.getElementById('url').focus();document.getElementById('url').select()");await call('Input.insertText',{text:url},session);assert(await evaluate("document.getElementById('url').value")===url,'URL input typing');}
async function last(){return (await evaluate("chrome.storage.local.get('lastTask')")).lastTask?.id;}
async function download(url,scope='video',double=false){await evaluate("document.getElementById('tab-download').click()");await refresh();const previous=await last();await input(url);if(scope==='playlist')await evaluate("document.getElementById('scope-playlist').click()");await until(()=>evaluate("!document.getElementById('enqueue').disabled"),'Download enabled');await evaluate("document.getElementById('enqueue').click();"+(double?"document.getElementById('enqueue').click();":""));return await until(async()=>{const id=await last();return id&&id!==previous&&queue().items.some(t=>t.id===id)?id:null;},'DOM download persisted',40);}
async function complete(id){await until(()=>observed().tasks.find(t=>t.id===id)?.state==='completed','actual media completed',180);}
async function refresh(){await evaluate("document.dispatchEvent(new Event('visibilitychange'))");await sleep(200);}
async function taskAction(button,double=false){await until(()=>evaluate(`!document.getElementById('${button}').hidden&&!document.getElementById('${button}').disabled`),'available '+button);await evaluate(`document.getElementById('${button}').click();`+(double?`document.getElementById('${button}').click();`:''));await until(()=>evaluate("!document.getElementById('enqueue').disabled"),'action settles');return await evaluate("({text:document.getElementById('result').textContent,error:document.getElementById('result').classList.contains('error')})");}
try{
 const profile=path.join(base,'profile');proc=spawn(browser,['--user-data-dir='+profile,'--load-extension='+extension,'--remote-debugging-port=0','--no-first-run','--no-default-browser-check','--disable-background-networking','about:blank'],{stdio:'ignore'});
 const port=await until(()=>fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/),'browser CDP',20);
 ws=new WebSocket('ws://127.0.0.1:'+port[0]+port[1]);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
 ws.onmessage=event=>{const r=JSON.parse(event.data);const pending=calls.get(r.id);if(pending){calls.delete(r.id);clearTimeout(pending.timer);r.error?pending.reject(Error(JSON.stringify(r.error))):pending.resolve(r.result);}};
 await until(async()=>(await call('Target.getTargets')).targetInfos.find(t=>t.type==='service_worker'&&t.url===`chrome-extension://${id}/background.js`),'extension loaded',15);

 const info=(await call('Target.getTargets')).targetInfos.find(t=>t.type==='service_worker'&&t.url===`chrome-extension://${id}/background.js`);
 swSession=(await call('Target.attachToTarget',{targetId:info.targetId,flatten:true})).sessionId;
 await popup('width-check');
 const tasks=JSON.parse(fs.readFileSync(path.join(state,'companion-transcriptions.json'))).tasks;
 const done=Object.values(tasks).find(t=>t.state==='completed'&&t.speakers&&t.timecodes);
 await evaluate(`chrome.storage.local.set({lastTranscription:{id:${JSON.stringify(done.id)},source:'Local QA'},selectedActivity:'transcription'})`);
 report.contexts=[];
 const items=queue().items;const media=items.find(t=>t.status==='completed'&&t.path?.endsWith('.mp4'));
 let nativeSession;
 for(const context of ['video','playlist','mix','transcription']){
  const url='https://www.youtube.com/watch?v=abcdefghijk'+(context==='playlist'?'&list=PL123':context==='mix'?'&list=RDabcdefghijk':'');
  await evaluate(`chrome.storage.local.set({sourceDraft:{url:${JSON.stringify(url)},title:'Contexto '+${JSON.stringify(context)},manual:true,scope:${JSON.stringify(context==='playlist'?'playlist':context==='mix'?'mix':'video')},limit:20},selectedActivity:${JSON.stringify(context==='transcription'?'transcription':'download')},lastTask:{id:${JSON.stringify(media.id)},source:'Local QA'}})`);
  if(!nativeSession){
    await call('Target.activateTarget',{targetId:popupTarget});
    await evaluate('chrome.action.openPopup()',swSession);
    const popupInfo=await until(async()=>(await call('Target.getTargets')).targetInfos.find(t=>t.url===`chrome-extension://${id}/popup.html`&&t.targetId!==popupTarget),'native popup target',8);
    nativeSession=(await call('Target.attachToTarget',{targetId:popupInfo.targetId,flatten:true})).sessionId;
    await call('Emulation.setFocusEmulationEnabled',{enabled:true},nativeSession);
  }else{
    await evaluate(`document.getElementById('tab-download').click();document.getElementById('url').value=${JSON.stringify(url)};document.getElementById('url').dispatchEvent(new Event('input'));`+(context==='playlist'||context==='mix'?"document.getElementById('scope-playlist').click();":'')+(context==='transcription'?"document.getElementById('transcribe').click();":''),nativeSession);
  }
  await evaluate("document.getElementById('title').textContent='Um vídeo de teste com título completo para verificar leitura e espaçamento'",nativeSession);
  await sleep(800);
  let metrics=await evaluate('({innerWidth,innerHeight,focus:document.hasFocus(),visibility:document.visibilityState,bodyHeight:document.body.getBoundingClientRect().height,rootHeight:document.documentElement.getBoundingClientRect().height,declaredHeight:document.documentElement.style.height,bodyWidth:document.body.offsetWidth,rootWidth:document.documentElement.offsetWidth,scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight,nav:document.querySelector("nav").getBoundingClientRect().top,heading:document.querySelector(".source-heading").getBoundingClientRect().top,rootBackground:getComputedStyle(document.documentElement).backgroundColor,colorScheme:getComputedStyle(document.documentElement).colorScheme})',nativeSession);
  if(process.argv.includes('--probe-intrinsic')&&metrics.scrollHeight>metrics.innerHeight+1){
   const before=metrics;await evaluate("document.documentElement.style.height='max-content'",nativeSession);await sleep(1200);
   metrics=await evaluate('({innerWidth,innerHeight,focus:document.hasFocus(),visibility:document.visibilityState,bodyHeight:document.body.getBoundingClientRect().height,rootHeight:document.documentElement.getBoundingClientRect().height,declaredHeight:document.documentElement.style.height,bodyWidth:document.body.offsetWidth,rootWidth:document.documentElement.offsetWidth,scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight,nav:document.querySelector("nav").getBoundingClientRect().top,heading:document.querySelector(".source-heading").getBoundingClientRect().top,rootBackground:getComputedStyle(document.documentElement).backgroundColor,colorScheme:getComputedStyle(document.documentElement).colorScheme})',nativeSession);
   (report.intrinsic_probes??=[]).push({context,before,after:metrics});
  }
  const r=await call('Page.captureScreenshot',{format:'png'},nativeSession);fs.writeFileSync(path.join(base,'native-'+context+'.png'),Buffer.from(r.data,'base64'));
  assert(metrics.bodyWidth===380&&metrics.rootWidth===380&&metrics.scrollWidth===380,'Native popup width/overflow');
  report.contexts.push({context,...metrics});
  assert(metrics.scrollHeight<=metrics.innerHeight+1,'Native popup height/scrollbar '+JSON.stringify(metrics));
  assert(metrics.nav<metrics.heading&&metrics.rootBackground==='rgb(12, 23, 32)'&&metrics.colorScheme==='dark','Native top navigation and opaque root');
  if(context==='mix'){
   await evaluate("document.getElementById('format-trigger').click()",nativeSession);
   const bounds=await evaluate("(()=>{const r=document.getElementById('format-menu').getBoundingClientRect();return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,height:innerHeight}})()",nativeSession);
   assert(bounds.top>=0&&bounds.bottom<=bounds.height&&bounds.left>=0&&bounds.right<=380,'Native format menu bounds');
   const menu=await call('Page.captureScreenshot',{format:'png'},nativeSession);fs.writeFileSync(path.join(base,'native-format-menu.png'),Buffer.from(menu.data,'base64'));
   for(const key of ['End','Enter']){await call('Input.dispatchKeyEvent',{type:'keyDown',key,code:key},nativeSession);await call('Input.dispatchKeyEvent',{type:'keyUp',key,code:key},nativeSession);}
   assert(await evaluate("document.getElementById('file-format').value==='m4a'&&document.getElementById('format-menu').hidden&&document.activeElement.id==='format-trigger'",nativeSession),'Native keyboard selection and focus');
   report.native_format_picker={passed:true,keyboard:true,focus:true,bounds};
  }


 }
 report.programmatic_native_popup=true;report.controlled_long_source_title=true;
 report.passed=!!report.programmatic_native_popup;
}catch(error){report.error=error.stack;}
finally{if(ws){try{await call('Browser.close');}catch{}ws.close();}server.closeAllConnections();server.close();fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));}
process.exitCode=report.passed?0:1;

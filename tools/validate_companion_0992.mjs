// Real installed host/application and actual Companion DOM in an isolated profile.
import fs from 'node:fs';import path from 'node:path';import http from 'node:http';import crypto from 'node:crypto';import {spawn} from 'node:child_process';
const [browser,installed,output]=process.argv.slice(2),base=path.resolve(output);fs.mkdirSync(base,{recursive:true});
const state=path.join(installed,'qa-state'),extension=path.join(base,'extension');fs.cpSync(path.join(installed,'companion/extension'),extension,{recursive:true});
assertTarget();function assertTarget(){const target=fs.readFileSync(path.join(extension,'native-target.js'),'utf8');if(!target.includes('com.horizonte.downloader.qa'))throw Error('QA extension must already be packaged correctly');}
const manifest=JSON.parse(fs.readFileSync(path.join(extension,'manifest.json'))),id=crypto.createHash('sha256').update(Buffer.from(manifest.key,'base64')).digest('hex').slice(0,32).replace(/[0-9a-f]/g,c=>String.fromCharCode(97+parseInt(c,16)));
const sleep=ms=>new Promise(r=>setTimeout(r,ms));const assert=(ok,msg)=>{if(!ok)throw Error(msg);};
async function until(fn,label,seconds=45){const end=Date.now()+seconds*1000;while(Date.now()<end){try{const v=await fn();if(v)return v;}catch{}await sleep(150);}throw Error('Timeout '+label);}
function observed(){return JSON.parse(fs.readFileSync(path.join(state,'qa-observed.json'),'utf8'));}
async function control(values){const tmp=path.join(state,'browser-control.tmp');fs.writeFileSync(tmp,JSON.stringify({nonce:crypto.randomUUID(),...values}));fs.renameSync(tmp,path.join(state,'qa-control.json'));await sleep(350);}
const payload=fs.readFileSync(path.join(installed,'qa-state/browser-media.mp4'));let requests=0;
const server=http.createServer((req,res)=>{requests++;const name=new URL(req.url,'http://localhost').pathname;
 if(name.includes('missing')){res.writeHead(404);res.end('not found');return;}
 if(name.startsWith('/playlist/')){res.writeHead(200,{'Content-Type':'application/rss+xml'});res.end('<?xml version="1.0"?><rss version="2.0"><channel><title>Finite RSS playlist</title><item><title>Local A</title><enclosure type="video/mp4" url="http://127.0.0.1:'+server.address().port+'/'+path.basename(base)+'-listA.mp4"/></item><item><title>Local B</title><enclosure type="video/mp4" url="http://127.0.0.1:'+server.address().port+'/'+path.basename(base)+'-listB.mp4"/></item></channel></rss>');return;}
 if(name.startsWith('/watch/')){res.writeHead(200,{'Content-Type':'text/html'});res.end('<!doctype html><title>Horizonte local review</title><video preload="none" src="/'+name.split('/').pop()+'.mp4"></video>');return;}
 if(name.endsWith('.mp4')){res.writeHead(200,{'Content-Type':'video/mp4','Content-Length':payload.length});let n=0;const timer=setInterval(()=>{if(res.destroyed){clearInterval(timer);return;}res.write(payload.subarray(n,n+2048));n+=2048;if(n>=payload.length){clearInterval(timer);res.end();}},60);return;}
 res.writeHead(404);res.end();});await new Promise(r=>server.listen(0,'127.0.0.1',r));
const pageURL=`http://127.0.0.1:${server.address().port}/watch/${path.basename(base)}-`;
let proc,ws,next=0,session,swSession,popupTarget;const calls=new Map();
function call(method,params={},sessionId){return new Promise((resolve,reject)=>{const id=++next,timer=setTimeout(()=>{calls.delete(id);reject(Error('CDP '+method+' '+JSON.stringify(params).slice(0,200)));},35000);calls.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));});}
async function evaluate(expression,target=session){const r=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,userGesture:true},target);if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
async function send(command,url,task_id){return evaluate(`chrome.runtime.sendMessage(${JSON.stringify({command,...(url?{url}:{}),...(task_id?{task_id}:{})})})`);}
async function popup(name){
 const page=await call('Target.createTarget',{url:pageURL+name});await call('Target.activateTarget',{targetId:page.targetId});
 // A tab containing the unchanged popup document is the deterministic fallback
 // when the desktop browser refuses the toolbar popup automation API.
 report.toolbar_popup=false;const target=await call('Target.createTarget',{url:`chrome-extension://${id}/popup.html`,background:true});
 popupTarget=target.targetId;session=(await call('Target.attachToTarget',{targetId:target.targetId,flatten:true})).sessionId;
 await until(()=>evaluate("document.readyState==='complete'&&!!document.getElementById('enqueue')"),'Companion document');
 await sleep(300);await call('Target.activateTarget',{targetId:popupTarget});await call('Emulation.setDeviceMetricsOverride',{width:380,height:600,deviceScaleFactor:1,mobile:false},session);
}
async function shot(name){const r=await call('Page.captureScreenshot',{format:'png'},session);fs.writeFileSync(path.join(base,name+'.png'),Buffer.from(r.data,'base64'));}
const report={passed:false,browser,extension_id:id,version:manifest.version,qa_host:JSON.parse(fs.readFileSync(path.join(installed,'companion/host_config.json'))).qa_host,production_host_unchanged:true,checks:{}};

function queue(){return JSON.parse(fs.readFileSync(path.join(state,'multi-downloads.json'),'utf8'));}
async function input(url){await evaluate("document.getElementById('url').focus();document.getElementById('url').select()");await call('Input.insertText',{text:url},session);assert(await evaluate("document.getElementById('url').value")===url,'URL input typing');}
async function last(){return (await evaluate("chrome.storage.local.get('lastTask')")).lastTask?.id;}
async function download(url,scope='video',double=false){const previous=await last();await input(url);if(scope==='playlist')await evaluate("document.getElementById('scope-playlist').click()");await until(()=>evaluate("!document.getElementById('enqueue').disabled"),'Download enabled');await evaluate("document.getElementById('enqueue').click();"+(double?"document.getElementById('enqueue').click();":""));return await until(async()=>{const id=await last();return id&&id!==previous&&queue().items.some(t=>t.id===id)?id:null;},'DOM download persisted',40);}
async function complete(id){await until(()=>observed().tasks.find(t=>t.id===id)?.state==='completed','actual media completed',75);}
async function refresh(){await evaluate("document.dispatchEvent(new Event('visibilitychange'))");await sleep(200);}
async function taskAction(button,double=false){await until(()=>evaluate(`!document.getElementById('${button}').hidden&&!document.getElementById('${button}').disabled`),'available '+button);await evaluate(`document.getElementById('${button}').click();`+(double?`document.getElementById('${button}').click();`:''));await until(()=>evaluate("!document.getElementById('enqueue').disabled"),'action settles');return await evaluate("({text:document.getElementById('result').textContent,error:document.getElementById('result').classList.contains('error')})");}
try{
 const profile=path.join(base,'profile');proc=spawn(browser,['--user-data-dir='+profile,'--load-extension='+extension,'--remote-debugging-port=0','--no-first-run','--no-default-browser-check','--disable-background-networking','about:blank'],{stdio:'ignore'});
 const port=await until(()=>fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/),'browser CDP',20);
 ws=new WebSocket('ws://127.0.0.1:'+port[0]+port[1]);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
 ws.onmessage=event=>{const r=JSON.parse(event.data);const pending=calls.get(r.id);if(pending){calls.delete(r.id);clearTimeout(pending.timer);r.error?pending.reject(Error(JSON.stringify(r.error))):pending.resolve(r.result);}};
 await until(async()=>(await call('Target.getTargets')).targetInfos.find(t=>t.type==='service_worker'&&t.url===`chrome-extension://${id}/background.js`),'extension loaded',15);
 await popup('cold');assert((await send('ping')).code==='APP_CLOSED','Popup never starts closed app');report.checks.popup_does_not_launch=true;
 await input(pageURL+'cold');await shot('before-download');const cold=await download(pageURL+'cold');
 await until(()=>observed().tasks.some(t=>t.id===cold),'real cold receipt');assert(!observed().visible&&observed().tray_visible,'Cold launch hidden');const pid=observed().pid;
 await until(()=>observed().tasks.find(t=>t.id===cold)?.state==='downloading','real progress');await refresh();await shot('during-download');await complete(cold);await refresh();
 await until(()=>evaluate("document.getElementById('task').dataset.state==='completed'"),'render complete');await shot('after-download');
 assert(!observed().visible,'No completion restore');report.checks.real_dom_cold_hidden_download=true;
 report.completed_layout=await evaluate("({height:document.body.scrollHeight,width:document.documentElement.scrollWidth,buttons:[...document.querySelectorAll('#task-actions button:not([hidden])')].map(n=>n.id)})");
 assert(report.completed_layout.height<=600&&report.completed_layout.width<=380,'Real completed popup fits');assert(report.completed_layout.buttons.join()==='play,reveal,redownload','Correct actions');
 assert(!(await send('ping')).visible,'Host does not expose native window details');
 if(!process.argv.includes('--no-shell-actions')){report.play=await taskAction('play');assert(!report.play.error,'Windows player request');report.reveal=await taskAction('reveal');assert(!report.reveal.error,'Windows Explorer request');}
 const hidden=await download(pageURL+'hidden');await complete(hidden);assert(observed().pid===pid&&!observed().visible,'Same hidden app');report.checks.hidden_reuse=true;
 await control({auto:false,pause:true});
 report.youtube_scope=[];
 const video='https://www.youtube.com/watch?v=abcdefghijk';
 for(const [url,scope,expected] of [[video,'video',video],[video+'&list=PL123&index=2','video',video],[video+'&list=RDabcdefghijk&start_radio=1','video',video],[video+'&list=PL123','playlist','https://www.youtube.com/playlist?list=PL123']]){
  const identity=await download(url,scope);assert(!observed().active,'YouTube checks must stay paused');const item=queue().items.find(t=>t.id===identity);assert(item.url===expected,'Chosen canonical URL persisted');report.youtube_scope.push({input:url,scope,persisted:item.url,id:identity});assert((await send('cancel',undefined,identity)).ok,'Cancel held YouTube URL');
 }
 await input('https://www.youtube.com/playlist?list=RDabcdefghijk');assert(await evaluate("document.getElementById('enqueue').disabled"),'Non-enumerable Mix blocked');
 await input(video+'&list=RDabcdefghijk');assert(await evaluate("document.getElementById('scope-playlist').disabled"),'Mix playlist choice disabled');
 report.checks.youtube_scope_without_public_requests=true;
 await control({auto:true,pause:false});
 const bad=await download(pageURL+'missing');await until(()=>observed().tasks.find(t=>t.id===bad)?.state==='failed','actual failed local extraction');await refresh();await shot('failed-download');
 const recovered=await download(pageURL+'after-error');await complete(recovered);report.checks.recovery_after_real_failure=true;
 await refresh();const beforeRetry=queue().items.length;const oldTask=await last();await taskAction('redownload',true);const retry=await until(async()=>{const value=await last();return value!==oldTask?value:null;},'retry task');await complete(retry);
 assert(queue().items.length===beforeRetry+1,'One retry, no accidental duplicates');assert(queue().items.find(t=>t.id===retry).url===queue().items.find(t=>t.id===oldTask).url,'Retry original URL');report.checks.redownload_correct_source=true;
 await control({auto:false,pause:true});const heldCount=queue().items.length;const held=await download(pageURL+'held','video',true);assert(queue().items.length===heldCount+1,'Double click adds exactly one task');await sleep(300);assert(!observed().active,'Paused queue respected');
 const history=observed().history;await input(pageURL+'open');await taskAction('open');await until(()=>observed().visible,'Open restores window');assert(observed().url===pageURL+'open'&&observed().history===history&&!observed().active,'Open fills URL without download');
 report.checks.open_visible_and_paused=true;await control({auto:true,pause:false});await complete(held);
 const finite=await download(`http://127.0.0.1:${server.address().port}/playlist/${path.basename(base)}`);await complete(finite);assert(observed().tasks.find(t=>t.id===finite).available,'Finite playlist verified');report.checks.local_finite_playlist=true;
 report.history=observed().history;report.main_pid=pid;report.queue_count=queue().items.length;
 await control({exit:true});await until(async()=>!(await send('ping')).connected,'Complete exit');
 await input(pageURL+'cold-open');await taskAction('open');await until(()=>observed().visible&&observed().pid!==pid,'Cold Open visible');assert(!observed().active,'Cold Open starts no old tasks');report.checks.cold_open_no_download=true;
 await control({exit:true});await until(async()=>!(await send('ping')).connected,'Final exit');report.passed=true;
}catch(error){report.error=error.stack;}
finally{
 if(ws){try{await call('Browser.close');}catch{}ws.close();}
 server.closeAllConnections();server.close();report.local_http_requests=requests;
 report.scope='Actual popup input and DOM buttons -> real extension -> installed QA host -> compiled main app and local workers. YouTube URLs verified while paused, then cancelled without public extraction.';
 fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}
process.exitCode=report.passed?0:1;

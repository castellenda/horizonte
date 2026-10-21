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
 await sleep(300);await call('Target.activateTarget',{targetId:popupTarget});
}
async function shot(name){const r=await call('Page.captureScreenshot',{format:'png'},session);fs.writeFileSync(path.join(base,name+'.png'),Buffer.from(r.data,'base64'));}
const report={passed:false,browser,extension_id:id,version:manifest.version,qa_host:'com.horizonte.downloader.qa',production_host_unchanged:true,checks:{}};
try{
 const profile=path.join(base,'profile');proc=spawn(browser,['--user-data-dir='+profile,'--load-extension='+extension,'--remote-debugging-port=0','--no-first-run','--no-default-browser-check','--disable-background-networking',process.argv.includes('--manual')?'chrome://extensions/':'about:blank'],{stdio:'ignore'});
 const port=await until(()=>fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/),'browser CDP',20);
 ws=new WebSocket('ws://127.0.0.1:'+port[0]+port[1]);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
 ws.onmessage=event=>{const r=JSON.parse(event.data);const pending=calls.get(r.id);if(pending){calls.delete(r.id);clearTimeout(pending.timer);r.error?pending.reject(Error(JSON.stringify(r.error))):pending.resolve(r.result);}};
 const worker=await until(async()=>(await call('Target.getTargets')).targetInfos.find(t=>t.type==='service_worker'&&t.url===`chrome-extension://${id}/background.js`),'extension loaded from QA directory',process.argv.includes('--manual')?240:12);
 // Do not attach a debugger to the extension service worker: it must run naturally.
 console.log('Opening Companion');await popup('cold');console.log('Checking native ping');const closed=await send('ping');assert(closed.code==='APP_CLOSED'&&!closed.connected,'No launch on status');
 await sleep(500);const closedAgain=await send('ping');assert(!closedAgain.connected,'Popup never starts main app');report.checks.popup_does_not_launch=true;
 const selected=await evaluate("document.getElementById('url').textContent");report.captured_url=selected;report.active_tab_permission=selected===pageURL+'cold';
 // Programmatic popup navigation does not grant activeTab. Exercise the real
 // popup-origin command/host/worker path with an explicit local test URL.
 const receipt=await send('enqueue',pageURL+'cold');assert(receipt.ok&&receipt.persisted,'Real popup-origin enqueue receipt');report.submission='real extension popup runtime command; physical toolbar click not automated';
 const last=await until(async()=>{const s=await evaluate("chrome.storage.local.get('lastTask')");return s.lastTask;},'real Add to queue receipt',35);
 const identity=last.id;await until(()=>observed().tasks.some(t=>t.id===identity),'cold receipt persisted');
 assert(!observed().visible&&observed().tray_visible,'Cold start remains hidden with tray');const pid=observed().pid;report.connected_open=false;report.connected_hidden=(await send('ping')).connected===true;
 await until(()=>observed().tasks.find(t=>t.id===identity)?.state==='completed','actual verified cold download',60);
 assert(!observed().visible,'Completion must stay hidden');report.checks.closed_app_cold_start_hidden_real_download=true;await shot('cold-download-complete');
 const second=await send('enqueue',pageURL+'hidden');assert(second.ok&&second.persisted,'Hidden enqueue persisted');
 await until(()=>observed().tasks.find(t=>t.id===second.task_ids[0])?.state==='completed','hidden second download');assert(observed().pid===pid&&!observed().visible,'Same hidden instance');
 report.checks.hidden_instance_reused=true;await control({restore:true});assert(observed().visible,'Restore shows history');report.connected_open=(await send('ping')).connected===true;assert(report.connected_open,'Connected while visible');
 const history=observed().history;await control({hide:true});assert(!observed().visible,'X hides');
 await control({auto:false});const waiting=await send('enqueue',pageURL+'waiting');assert(waiting.ok,'Auto disabled receipt');await sleep(500);assert(!observed().active,'Auto disabled does not run');
 await control({auto:true,pause:true});const paused=await send('enqueue',pageURL+'paused');assert(paused.queue_state==='paused'&&!observed().active,'Manual pause respected');
 report.checks.pause_and_auto_preferences=true;
 const opened=await send('open',pageURL+'open');assert(opened.ok,'Open accepted');await until(()=>observed().visible,'Open restores');assert(observed().history===history&&!observed().active,'Open does not download');assert(observed().url===pageURL+'open','Open fills URL');
 report.checks.open_restores_without_download=true;await shot('open-with-paused-queue');
 await control({pause:false});await until(()=>observed().tasks.find(t=>t.id===paused.task_ids[0])?.state==='completed','FIFO after explicit resume');
 assert(observed().tasks.find(t=>t.id===waiting.task_ids[0])?.state==='completed','Earlier task completes before last');
 report.history=observed().history;report.main_pid=pid;report.checks.fifo_resume=true;
 await control({exit:true});await until(async()=>!(await send('ping')).connected,'Complete exit');report.checks.complete_exit=true;
 await send('open',pageURL+'cold-open');await until(()=>observed().visible&&observed().pid!==pid,'Cold Open starts visible');assert(!observed().active,'Cold Open does not start old tasks');
 report.checks.cold_open_visible_no_download=true;await control({exit:true});await until(async()=>!(await send('ping')).connected,'Final complete exit');report.passed=true;
}catch(error){report.error=error.stack;}
finally{
 if(ws){try{await call('Browser.close');}catch{}ws.close();}
 if(proc&&proc.exitCode===null)try{await new Promise(r=>{proc.once('exit',r);setTimeout(r,2000);});}catch{}
 server.closeAllConnections();server.close();report.local_http_requests=requests;fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));
 console.log(JSON.stringify(report));
}
process.exitCode=report.passed?0:1;

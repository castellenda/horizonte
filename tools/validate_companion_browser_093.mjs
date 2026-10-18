// Bounded real-browser/compiled-app check. Only an owned loopback server is used.
import fs from 'node:fs';import path from 'node:path';import http from 'node:http';import crypto from 'node:crypto';import {spawn} from 'node:child_process';
const root=process.cwd(),base=path.join(root,'data/companion-0.9.3','frozen-'+Date.now());fs.mkdirSync(base,{recursive:true});
const installedRoot=process.env.HORIZONTE_TEST_INSTALL_ROOT||path.join(root,'dist/HorizonteDownloader-0.9.3'); const executable=path.join(installedRoot,'HorizonteDownloader-0.9.3.exe');
const browser=process.argv[2]||'C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe';
const profile=path.join(base,'browser-profile'),extension=path.join(installedRoot,'companion/extension');
const manifest=JSON.parse(fs.readFileSync(path.join(extension,'manifest.json')));
const id=crypto.createHash('sha256').update(Buffer.from(manifest.key,'base64')).digest('hex').slice(0,32).replace(/[0-9a-f]/g,c=>String.fromCharCode(97+parseInt(c,16)));
let publicRequests=0,requests=0,appProcess,browserProcess,ws,session,swSession,popupId;const errors=[];const samples=[];
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function assert(value,message){if(!value)throw new Error(message);}
async function until(fn,label,timeout=90000){const end=Date.now()+timeout;while(Date.now()<end){const value=await fn();if(value)return value;await sleep(180);}throw new Error('Timeout '+label);}
const media=path.join(root,'data/v082-queue-media');
const server=http.createServer((req,res)=>{
 requests++;const name=new URL(req.url,'http://localhost').pathname;
 if(name.startsWith('/watch/')){const title=name.split('/').pop();res.writeHead(200,{'Content-Type':'text/html'});res.end('<!doctype html><title>Owned '+title+'</title><video preload="none" src="/'+title+'.m3u8"></video>');return;}
 const file=name.endsWith('.m3u8')?path.join(media,'720.m3u8'):/^\/720-\d+\.ts$/.test(name)?path.join(media,name.slice(1)):null;
 if(name.includes('missing')||!file||!fs.existsSync(file)){res.writeHead(404);res.end('not found');return;}
 res.writeHead(200,{'Content-Type':name.endsWith('.m3u8')?'application/vnd.apple.mpegurl':'video/mp2t'});
 const stream=fs.createReadStream(file,{highWaterMark:8192});stream.on('data',block=>{if(res.destroyed){stream.destroy();return;}res.write(block);if(name.endsWith('.ts')){stream.pause();setTimeout(()=>stream.resume(),55);}});stream.on('end',()=>res.end());stream.on('error',()=>res.destroy());res.on('close',()=>stream.destroy());
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const port=server.address().port;
fs.writeFileSync(path.join(base,'config.json'),JSON.stringify({base,port}));
let next=0;const waiting=new Map();
function call(method,params={},sessionId){return new Promise((resolve,reject)=>{const n=++next;const timer=setTimeout(()=>{waiting.delete(n);reject(new Error('CDP '+method));},25000);waiting.set(n,[resolve,reject,timer]);ws.send(JSON.stringify({id:n,method,params,...(sessionId?{sessionId}:{})}));});}
async function evaluate(expression,target=session){const r=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,userGesture:true},target);if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
async function send(command,url,task_id){return evaluate(`chrome.runtime.sendMessage(${JSON.stringify({command,...(url?{url}:{}),...(task_id?{task_id}:{})})})`);}
const url=name=>`http://127.0.0.1:${port}/watch/${name}`;
function observed(){try{return JSON.parse(fs.readFileSync(path.join(base,'observed.json')));}catch{return {};}}
async function control(data){fs.writeFileSync(path.join(base,'control.json'),JSON.stringify({...data,nonce:Date.now()}));await sleep(400);}
async function startApp(){try{fs.unlinkSync(path.join(base,'control.json'));}catch{}const env={...process.env};delete env.DOWNLOADER_DATA;delete env.QT_QPA_PLATFORM;appProcess=spawn(executable,['--companion-flow-check',path.join(base,'config.json')],{env,stdio:['ignore',fs.openSync(path.join(base,'app.log'),'a'),fs.openSync(path.join(base,'app-error.log'),'a')]});await until(()=>observed().pid===appProcess.pid,'visible compiled GUI');}
async function popup(pageUrl){
 if(pageUrl){const page=await call('Target.createTarget',{url:pageUrl});await call('Target.activateTarget',{targetId:page.targetId});}
 const before=(await call('Target.getTargets')).targetInfos.map(x=>x.targetId);
 let nativePopup=true;
 try{if(process.argv.includes('--no-popup'))throw new Error('Toolbar popup unavailable in automated session; use the same popup document in a tab');await evaluate('(async()=>{const wins=await chrome.windows.getAll();await chrome.windows.update(wins[0].id,{focused:true});await chrome.action.openPopup({windowId:wins[0].id});})()',swSession);}catch(error){nativePopup=false;report.popup_api_error=error.message;}
 let target;for(let n=0;n<12;n++){target=(await call('Target.getTargets')).targetInfos.find(x=>x.url==='chrome-extension://'+id+'/popup.html'&&!before.includes(x.targetId));if(target)break;await sleep(100);}
 if(!target){nativePopup=false;const created=await call('Target.createTarget',{url:'chrome-extension://'+id+'/popup.html'});target={targetId:created.targetId};}
 popupId=target.targetId;await call('Target.activateTarget',{targetId:popupId});session=(await call('Target.attachToTarget',{targetId:popupId,flatten:true})).sessionId;
 await until(()=>evaluate(`!!document.getElementById('enqueue')&&document.readyState==='complete'`),'popup document');await sleep(400);return nativePopup;
}
async function status(identity){const value=await send('status',undefined,identity);assert(value.ok&&value.connected,'status from main GUI');samples.push(value.task);return value.task;}
async function screenshot(name){try{const shot=await call('Page.captureScreenshot',{format:'png'},session);fs.writeFileSync(path.join(base,name+'.png'),Buffer.from(shot.data,'base64'));}catch(e){errors.push('capture '+e.message);}}
let report={base,extension_id:id,extension_version:manifest.version,public_requests:0};
try{
 browserProcess=spawn(browser,['--user-data-dir='+profile,'--load-extension='+extension,'--remote-debugging-port=0','--no-first-run','--no-default-browser-check',process.argv.includes('--manual-extension')?'chrome://extensions/':'about:blank'],{stdio:'ignore'});
 const active=await until(()=>{try{return fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/);}catch{return null;}},'DevTools');
 ws=new WebSocket('ws://127.0.0.1:'+active[0]+active[1]);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});ws.onmessage=e=>{const d=JSON.parse(e.data);if(d.id&&waiting.has(d.id)){const [resolve,reject,timer]=waiting.get(d.id);clearTimeout(timer);waiting.delete(d.id);d.error?reject(new Error(JSON.stringify(d.error))):resolve(d.result);}};
 const sw=await until(async()=>(await call('Target.getTargets')).targetInfos.find(x=>x.type==='service_worker'&&x.url==='chrome-extension://'+id+'/background.js'),'loaded extension',process.argv.includes('--manual-extension')?480000:12000);
 swSession=(await call('Target.attachToTarget',{targetId:sw.targetId,flatten:true})).sessionId;
 if(process.argv.includes('--no-popup')){const target=await call('Target.createTarget',{url:'chrome-extension://'+id+'/popup.html'});popupId=target.targetId;await call('Target.activateTarget',{targetId:popupId});session=(await call('Target.attachToTarget',{targetId:popupId,flatten:true})).sessionId;await sleep(500);report.native_popup=false;}else report.native_popup=await popup(url('one'));
 console.log('QA: extension document ready; checking closed app'); const closed=await send('ping');assert(!closed.connected,'closed application not falsely connected');report.closed=closed.code;
 if(process.argv.includes('--normal-closed')){
 const raw=command=>({v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),command});
 const native=req=>evaluate(`chrome.runtime.sendNativeMessage('com.horizonte.downloader',${JSON.stringify(req)})`,swSession);
 const first=await native({...raw('enqueue'),url:url('closed-normal')});assert(first.ok&&first.connected,'host launches normal GUI');
 fs.writeFileSync(path.join(root,'data/companion-0.9.3/normal-starting.json'),JSON.stringify({pid:first.pid,task_id:first.task_ids[0],source_url:url('closed-normal')}));
 const states=[];await until(async()=>{const value=await native({...raw('status'),task_id:first.task_ids[0]});states.push(value.task?.state);return value.task?.state==='completed'&&value.task.available;},'normal closed launch download');
 report={...report,passed:true,normal_start:true,pid:first.pid,task_id:first.task_ids[0],source_url:url('closed-normal'),states:[...new Set(states)],http_requests:requests};
 fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));fs.writeFileSync(path.join(root,'data/companion-0.9.3/normal-closed-latest.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
 }else{
 console.log('QA: starting installed app'); await startApp();await until(async()=> (await evaluate(`chrome.runtime.sendNativeMessage('com.horizonte.downloader',{v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),command:'ping'})`,swSession)).connected,'connected main GUI');if(!process.argv.includes('--no-popup'))report.native_popup=await popup(url('one'));
 const opened=await send('open',url('open-only'));assert(opened.ok,'open in installed Horizonte');await until(()=>observed().url===url('open-only'),'URL filled in main GUI');assert(!observed().busy&&observed().rows===0,'open does not enqueue or download');report.open_only={accepted:opened.code,url_filled:true,no_download:true};
 if(process.argv.includes('--smoke')){
 report.current_tab_detected=await evaluate(`document.getElementById('url').textContent`)===url('one');let identity;
 if(report.current_tab_detected){await evaluate(`document.getElementById('enqueue').click()`);const last=await until(()=>evaluate(`chrome.storage.local.get('lastTask').then(x=>x.lastTask)`),'popup click acknowledgement');identity=last.id;report.ui_button_clicked=true;}else{const accepted=await send('enqueue',url('smoke'));assert(accepted.ok,'browser enqueue');identity=accepted.task_ids[0];}
 await until(async()=>{const task=await status(identity);return task.state==='downloading'&&task.percent!==null;},'browser progress');await until(()=>evaluate(`document.getElementById('progress').hasAttribute('value')`),'rendered measurable progress');await screenshot('progress-native');
 await until(async()=>{const task=await status(identity);return task.state==='completed'&&task.available;},'browser local completion');await until(()=>evaluate(`!document.getElementById('reveal').hidden`),'rendered completion');await screenshot('completed-native');
const renderedColors={};
for(const state of ['waiting','analyzing','downloading','processing','completed','failed','cancelled']){
 renderedColors[state]=await evaluate(`(()=>{const node=document.getElementById('task');const original=node.dataset.state;node.dataset.state='${state}';const value=getComputedStyle(document.getElementById('state')).color;node.dataset.state=original;return value;})()`);
}
const rawReveal={v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),command:'reveal',task_id:identity};
const reveal=await evaluate(`chrome.runtime.sendNativeMessage('com.horizonte.downloader',${JSON.stringify(rawReveal)})`,swSession);
assert(reveal.ok,'folder shell action');
report.rendered_colors=renderedColors;report.folder={opened:reveal.ok,focused:reveal.focused};
report={...report,passed:true,browser,states:[...new Set(samples.map(x=>x.state))],history:observed().history,http_requests:requests};await control({close:true});await until(()=>appProcess.exitCode!==null,'close smoke GUI');const label=browser.includes('Google')?'chrome':browser.includes('Brave')?'brave-popup':'edge';fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));fs.writeFileSync(path.join(root,'data/companion-0.9.3/'+label+'-latest.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
 }else{
 const urlInPopup=await evaluate(`document.getElementById('url').textContent`);report.current_tab_detected=urlInPopup===url('one');
 if(report.current_tab_detected){await evaluate(`document.getElementById('enqueue').click()`);await until(()=>observed().rows===1,'button enqueue');}
 else{const value=await send('enqueue',url('one'));assert(value.ok,'enqueue command');}
 const last=await evaluate(`chrome.storage.local.get('lastTask')`);const first=last.lastTask.id;
 await until(async()=>{const s=await status(first);return s.state==='downloading';},'real progress');
 await until(()=>evaluate(`document.getElementById('state').textContent==='Baixando'&&document.getElementById('progress').hasAttribute('value')`),'popup live percentage');await screenshot('processing');
 await control({minimize:true});assert(observed().minimized,'GUI minimized');
 // Add while the first worker is active. The second item must wait.
 const second=await send('enqueue',url('two'));assert(second.ok,'second accepted');const secondId=second.task_ids[0];assert(observed().active===first,'serial FIFO');
 // Closing/reopening the actual popup must not stop the first worker or enqueue again.
 await call('Target.closeTarget',{targetId:popupId});await sleep(600);assert(observed().busy,'continues after popup closes');
 await popup(url('other-page'));const recovered=await evaluate(`chrome.storage.local.get('lastTask')`);assert(recovered.lastTask.id===secondId,'last task recovered separately from current tab');
 await until(async()=>{const s=await status(secondId);return s.state==='completed'&&s.available;},'verified completion');
 await until(()=>evaluate(`!document.getElementById('reveal').hidden`),'completed popup actions');await screenshot('completed');
 assert(observed().history===2,'verified main history');
 const shellAction=command=>evaluate(`chrome.runtime.sendNativeMessage('com.horizonte.downloader',${JSON.stringify({v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),command,task_id:secondId})})`,swSession);
 const reveal=await shellAction('reveal'),play=await shellAction('play');assert(reveal.ok&&play.ok,'file shell actions');report.file_actions={reveal:reveal.code,focused:reveal.focused,play:play.code};await popup(url('other-page'));
 // Preference off: persisted task, no worker; cancellation leaves its record.
 await control({auto:false,minimize:false});const disabled=await send('enqueue',url('disabled'));await sleep(600);assert(!observed().busy,'disabled auto-start');assert((await status(disabled.task_ids[0])).state==='pending_analysis','held pending');
 await send('cancel',undefined,disabled.task_ids[0]);assert((await status(disabled.task_ids[0])).state==='cancelled','cancel pending');
 // Pause even with auto preference on.
 await control({auto:true,pause:true});const paused=await send('enqueue',url('paused'));await sleep(400);assert(!observed().busy,'manual pause');await send('cancel',undefined,paused.task_ids[0]);await control({pause:false});
 const bad=await send('enqueue',url('missing'));await until(async()=>(await status(bad.task_ids[0])).state==='failed','real extraction failure');await screenshot('failed');
 const cancelled=await send('enqueue',url('cancel'));await until(async()=>(await status(cancelled.task_ids[0])).state==='downloading','cancel running download');await send('cancel',undefined,cancelled.task_ids[0]);await until(async()=>(await status(cancelled.task_ids[0])).state==='cancelled','worker cancellation');
 const beforeRestart=observed();await control({close:true});await until(()=>appProcess.exitCode!==null,'normal close');
 const closedAgain=await send('status',undefined,secondId);assert(!closedAgain.connected,'status must not reopen a closed app');await sleep(300);assert(appProcess.exitCode!==null,'poll has no auto-launch');
 await startApp();await until(async()=>(await send('ping')).connected,'reconnected after restart');assert(observed().rows===beforeRestart.rows&&observed().history===2,'queue/history survive restart');
 // Retry exactly the same raw request twice via Native Messaging: one new task.
 const raw={v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),command:'retry',task_id:cancelled.task_ids[0]};
 const native=async r=>evaluate(`chrome.runtime.sendNativeMessage('com.horizonte.downloader',${JSON.stringify(r)})`);
 const retry=await native(raw),duplicate=await native(raw);assert(retry.ok&&duplicate.duplicate&&retry.task_ids[0]===duplicate.task_ids[0],'durable retry idempotence');
 await until(async()=>(await status(retry.task_ids[0])).state==='completed','retry fresh extraction');
 // Browser protocols never accept paths/programs supplied by the extension.
 const invalid=await native({...raw,id:crypto.randomUUID().replaceAll('-',''),command:'play',path:'C:/Windows/notepad.exe'});assert(!invalid.ok,'arbitrary paths rejected');
 report={...report,passed:true,rows:observed().rows,history:observed().history,states:[...new Set(samples.map(x=>x.state))],progress_samples:samples.filter(x=>x.state==='downloading').slice(0,6),http_requests:requests,invalid:invalid.code,errors};
 await control({close:true});await until(()=>appProcess.exitCode!==null,'close final GUI');
 fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));fs.writeFileSync(path.join(root,'data/companion-0.9.3/frozen-latest.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}
}
}finally{
 if(appProcess?.exitCode===null){try{await control({close:true});await sleep(300);}catch{}if(appProcess.exitCode===null)appProcess.kill();}
 if(ws?.readyState===1){try{await call('Browser.close');}catch{}ws.close();}server.closeAllConnections();server.close();
}

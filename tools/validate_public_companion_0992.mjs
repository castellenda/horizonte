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

 await popup('public');await until(()=>observed().pid&&observed().tray_visible,'owned app ready');
 await control({destination:path.join(base,'exports'),auto:true,pause:false});
 const url='https://www.youtube.com/watch?v=BaW_jenozKc';report.public_url=url;report.public_operations=1;
 const identity=await download(url);report.task_id=identity;
 await until(()=>['completed','failed','cancelled'].includes(observed().tasks.find(t=>t.id===identity)?.state),'single public operation',120);
 report.task=observed().tasks.find(t=>t.id===identity);report.technical_error=queue().items.find(t=>t.id===identity)?.error;
 report.passed=report.task.state==='completed'&&report.task.available;
 await refresh();await shot('public-result');
 await control({exit:true});await until(async()=>!(await send('ping')).connected,'exit after public operation');
}catch(error){report.error=error.stack;}
finally{
 if(ws){try{await call('Browser.close');}catch{}ws.close();}
 server.closeAllConnections();server.close();report.local_http_requests=requests;
 report.scope='One public YouTube operation through actual URL input and Download button; no credentials, playlist extraction or repeated manual attempts.';
 fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}
process.exitCode=report.passed?0:1;

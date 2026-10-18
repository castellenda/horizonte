// Bounded real-browser/compiled-app check. Only an owned loopback server is used.
import fs from 'node:fs';import path from 'node:path';import http from 'node:http';import crypto from 'node:crypto';import {spawn} from 'node:child_process';
const root=process.cwd(),base=path.join(root,'data/companion-0.9.1','frozen-'+Date.now());fs.mkdirSync(base,{recursive:true});
const executable=path.join(root,'dist/HorizonteDownloader-0.9.1/HorizonteDownloader-0.9.1.exe');
const browser=process.argv[2]||'C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe';
const profile=path.join(base,'browser-profile'),extension=path.join(root,'dist/HorizonteDownloader-0.9.1/companion/extension');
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
 try{await evaluate('(async()=>{const wins=await chrome.windows.getAll();await chrome.windows.update(wins[0].id,{focused:true});await chrome.action.openPopup({windowId:wins[0].id});})()',swSession);}catch(error){nativePopup=false;report.popup_api_error=error.message;}
 let target;for(let n=0;n<12;n++){target=(await call('Target.getTargets')).targetInfos.find(x=>x.url==='chrome-extension://'+id+'/popup.html'&&!before.includes(x.targetId));if(target)break;await sleep(100);}
 if(!target){nativePopup=false;const created=await call('Target.createTarget',{url:'chrome-extension://'+id+'/popup.html'});target={targetId:created.targetId};}
 popupId=target.targetId;await call('Target.activateTarget',{targetId:popupId});session=(await call('Target.attachToTarget',{targetId:popupId,flatten:true})).sessionId;
 await until(()=>evaluate(`!!document.getElementById('enqueue')&&document.readyState==='complete'`),'popup document');await sleep(400);return nativePopup;
}
async function status(identity){const value=await send('status',undefined,identity);assert(value.ok&&value.connected,'status from main GUI');samples.push(value.task);return value.task;}
async function screenshot(name){try{const shot=await call('Page.captureScreenshot',{format:'png'},session);fs.writeFileSync(path.join(base,name+'.png'),Buffer.from(shot.data,'base64'));}catch(e){errors.push('capture '+e.message);}}
let report={base,extension_id:id,extension_version:manifest.version,public_requests:0};
try{
 browserProcess=spawn(browser,['--user-data-dir='+profile,'--load-extension='+extension,'--remote-debugging-port=0','--no-first-run','--no-default-browser-check','about:blank'],{stdio:'ignore'});
 const active=await until(()=>{try{return fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/);}catch{return null;}},'DevTools');
 ws=new WebSocket('ws://127.0.0.1:'+active[0]+active[1]);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});ws.onmessage=e=>{const d=JSON.parse(e.data);if(d.id&&waiting.has(d.id)){const [resolve,reject,timer]=waiting.get(d.id);clearTimeout(timer);waiting.delete(d.id);d.error?reject(new Error(JSON.stringify(d.error))):resolve(d.result);}};
 const sw=await until(async()=>(await call('Target.getTargets')).targetInfos.find(x=>x.type==='service_worker'&&x.url==='chrome-extension://'+id+'/background.js'),'extension',12000);
 swSession=(await call('Target.attachToTarget',{targetId:sw.targetId,flatten:true})).sessionId;
 await startApp();const page=await call('Target.createTarget',{url:url('native')});await call('Target.activateTarget',{targetId:page.targetId});
 await evaluate('(async()=>{const wins=await chrome.windows.getAll();await chrome.windows.update(wins[0].id,{focused:true});})()',swSession);
 fs.writeFileSync(path.join(root,'data/companion-0.9.1/native-ui-ready.json'),JSON.stringify({base,url:url('native'),pid:appProcess.pid}));console.log('Ready for native UI check');
 await until(()=>fs.existsSync(path.join(base,'manual-done.json')),'native popup action',150000);
 assert(observed().history===1&&observed().tasks.some(x=>x.state==='completed'&&x.available),'visible UI completed local media');
 report={...report,passed:true,native_human_ui:true,observation:observed(),http_requests:requests};
 fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));fs.writeFileSync(path.join(root,'data/companion-0.9.1/native-ui-final.json'),JSON.stringify(report,null,2));
 await control({close:true});await until(()=>appProcess.exitCode!==null,'close native UI test');
}finally{
 if(appProcess?.exitCode===null){try{await control({close:true});await sleep(500);}catch{}if(appProcess.exitCode===null)appProcess.kill();}
 if(ws?.readyState===1){try{await call('Browser.close');}catch{}ws.close();}server.closeAllConnections();server.close();
}

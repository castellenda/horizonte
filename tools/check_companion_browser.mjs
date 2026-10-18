// Test only the explicitly launched isolated Chromium development profile.
import fs from 'node:fs';import path from 'node:path';
const profile=path.resolve(process.argv[2]);const output=path.resolve(process.argv[3]);
const [port,endpoint]=fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/);
const manifest=JSON.parse(fs.readFileSync('companion/extension/manifest.json','utf8'));
const crypto=await import('node:crypto');const id=crypto.createHash('sha256').update(Buffer.from(manifest.key,'base64')).digest('hex').slice(0,32).replace(/[0-9a-f]/g,c=>String.fromCharCode(97+parseInt(c,16)));
const ws=new WebSocket('ws://127.0.0.1:'+port+endpoint);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
let serial=0;const waiting=new Map();ws.onmessage=event=>{const data=JSON.parse(event.data);if(data.id&&waiting.has(data.id)){const [resolve,reject,timer]=waiting.get(data.id);clearTimeout(timer);waiting.delete(data.id);data.error?reject(new Error(JSON.stringify(data.error))):resolve(data.result);}};
function call(method,params={},sessionId){return new Promise((resolve,reject)=>{const n=++serial;const timer=setTimeout(()=>{waiting.delete(n);reject(new Error('CDP timeout: '+method));},25000);waiting.set(n,[resolve,reject,timer]);ws.send(JSON.stringify({id:n,method,params,...(sessionId?{sessionId}:{})}));});}
try{
  const targets=(await call('Target.getTargets')).targetInfos;
  let target=targets.find(t=>t.type==='service_worker'&&t.url==='chrome-extension://'+id+'/background.js');
  if(!target){await call('Target.createTarget',{url:'chrome-extension://'+id+'/popup.html'});await new Promise(r=>setTimeout(r,500));target=(await call('Target.getTargets')).targetInfos.find(t=>t.type==='page'&&t.url==='chrome-extension://'+id+'/popup.html');}
  if(!target)throw new Error('Extension not loaded');
  const {sessionId}=await call('Target.attachToTarget',{targetId:target.targetId,flatten:true});
  const result=await call('Runtime.evaluate',{expression:`(async()=>{const request={v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),command:'ping'};const reply=await chrome.runtime.sendNativeMessage('com.horizonte.downloader',request);return {id:chrome.runtime.id,version:chrome.runtime.getManifest().version,permissions:chrome.runtime.getManifest().permissions,reply};})()`,awaitPromise:true,returnByValue:true},sessionId);
  if(result.exceptionDetails)throw new Error(JSON.stringify(result.exceptionDetails));
  const report=result.result.value;
  if(report.id!==id||report.reply.ok!==true)throw new Error('Native communication not confirmed');
  if(['--integration','--local-integration'].includes(process.argv[4])){
    const check=await call('Runtime.evaluate',{expression:`(async()=>{
      const make=(command,url)=>({v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),command,...(url?{url}:{})});
      const send=request=>chrome.runtime.sendNativeMessage('com.horizonte.downloader',request);
      const open=await send(make('open','https://example.invalid/companion-open'));
      const request=make('enqueue',${JSON.stringify(process.argv[4]==='--local-integration'?'https://example.invalid/companion-visible':'https://vimeo.com/826026805?fi=pl&fe=sh')});
      const first=await send(request), duplicate=await send(request);
      const extra=[];for(let i=0;i<2;i++)extra.push(await send(make('enqueue','https://example.invalid/companion-'+i)));
      const invalid=await send(make('enqueue','file:///C:/not-allowed'));
      await chrome.storage.local.set({qaRequest:request});
      return {open,request,first,duplicate,extra,invalid};})()`,awaitPromise:true,returnByValue:true},sessionId);
    if(check.exceptionDetails)throw new Error(JSON.stringify(check.exceptionDetails));
    report.integration=check.result.value;
    if(!report.integration.open.ok||!report.integration.first.ok||!report.integration.duplicate.duplicate||report.integration.invalid.ok)throw new Error('Integration checks failed');
  }
  if(process.argv[4]==='--retry-saved'){
    const retry=await call('Runtime.evaluate',{expression:`(async()=>{const {qaRequest}=await chrome.storage.local.get('qaRequest');return chrome.runtime.sendNativeMessage('com.horizonte.downloader',qaRequest);})()`,awaitPromise:true,returnByValue:true},sessionId);
    report.retry=retry.result.value;if(!report.retry?.duplicate)throw new Error('Restart duplicate protection failed');
  }
  if(process.argv[4]==='--popup-flow'){
    await call('Target.createTarget',{url:'https://example.com/'});
    const {targetId}=await call('Target.createTarget',{url:'chrome-extension://'+id+'/popup.html'});
    const popup=await call('Target.attachToTarget',{targetId,flatten:true});
    await new Promise(r=>setTimeout(r,700));
    const check=await call('Runtime.evaluate',{expression:`(async()=>{
      const enqueue=await chrome.runtime.sendMessage({command:'enqueue',url:'https://example.invalid/from-companion-popup'});
      const open=await chrome.runtime.sendMessage({command:'open',url:'https://example.invalid/open-from-companion-popup'});
      const ping=await chrome.runtime.sendMessage({command:'ping'});
      return {enqueue,open,ping};})()`,awaitPromise:true,returnByValue:true},popup.sessionId);
    if(check.exceptionDetails)throw new Error(JSON.stringify(check.exceptionDetails));
    report.popup=check.result.value;
    if(!report.popup.enqueue.ok||!report.popup.open.ok||!report.popup.ping.connected)throw new Error('Popup command route failed');
  }
  if(process.argv[4]==='--open-only'){
    const check=await call('Runtime.evaluate',{expression:`chrome.runtime.sendNativeMessage('com.horizonte.downloader',{v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),command:'open',url:'https://example.invalid/open-from-companion-popup'})`,awaitPromise:true,returnByValue:true},sessionId);
    report.open=check.result.value;if(!report.open?.ok)throw new Error('Open failed');
  }
  fs.writeFileSync(output,JSON.stringify({passed:true,...report},null,2));console.log(JSON.stringify(report));
}finally{ws.close();}

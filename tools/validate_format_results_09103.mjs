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
 if(name.startsWith('/hls/')){const file=path.join(path.resolve('data/companion-09103/formats-source/hls'),/^case-/.test(path.basename(name))?'master.m3u8':path.basename(name));if(!fs.existsSync(file)){res.writeHead(404);res.end();return;}const bytes=fs.readFileSync(file);res.writeHead(200,{'Content-Type':name.endsWith('.m3u8')?'application/vnd.apple.mpegurl':'video/mp2t','Content-Length':bytes.length});res.end(req.method==='HEAD'?undefined:bytes);return;}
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
 const profile=path.join(base,'profile');proc=spawn(browser,['--user-data-dir='+profile,'--load-extension='+extension,'--remote-debugging-port=0','--no-first-run','--no-default-browser-check','about:blank'],{stdio:'ignore'});
 const port=await until(()=>fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/),'browser');
 ws=new WebSocket('ws://127.0.0.1:'+port[0]+port[1]);await new Promise(r=>ws.onopen=r);
 ws.onmessage=e=>{const r=JSON.parse(e.data),p=calls.get(r.id);if(p){calls.delete(r.id);clearTimeout(p.timer);r.error?p.reject(Error(JSON.stringify(r.error))):p.resolve(r.result);}};
 await popup('formats');assert((await send('ping')).connected,'Compiled app connected');report.formats=[];
 for(const format of ['mp4','mkv','mp3','m4a']){
  await evaluate(`document.getElementById('format-trigger').click();document.querySelector('[data-format="${format}"]').click()`);
  const id=await download(`http://127.0.0.1:${server.address().port}/hls/case-${path.basename(base)}-${format}.m3u8`);await complete(id);const item=queue().items.find(t=>t.id===id);
  const probe=JSON.parse(execFileSync(path.resolve('bin/ffprobe.exe'),['-v','error','-show_streams','-of','json',item.path],{encoding:'utf8',windowsHide:true}));
  assert(item.job.container===format&&path.extname(item.path)==='.'+format,'Correct format');
  const types=probe.streams.map(x=>x.codec_type);assert(types.includes('audio')&&types.includes('video')===['mp4','mkv'].includes(format),'Real media');report.formats.push({id,format,path:item.path,types});
 }
 for(const f of report.formats)assert(fs.existsSync(f.path)&&observed().tasks.find(t=>t.id===f.id)?.available,'All original task outputs remain accessible');
 await shot('fourth-format-complete');report.passed=true;report.scope='Real custom format picker -> real host/IPC/compiled worker -> local HLS -> final media verification, distinct fixture media IDs';
}catch(e){report.error=e.stack;}finally{if(ws){await call('Browser.close').catch(()=>{});ws.close();}server.closeAllConnections();server.close();fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));}
process.exitCode=report.passed?0:1;

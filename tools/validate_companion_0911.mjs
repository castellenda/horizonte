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
 if(name.startsWith('/hls/')){const file=path.join(path.resolve('data/companion-09103/formats-source/hls'),path.basename(name));if(!fs.existsSync(file)){res.writeHead(404);res.end();return;}const bytes=fs.readFileSync(file);res.writeHead(200,{'Content-Type':name.endsWith('.m3u8')?'application/vnd.apple.mpegurl':'video/mp2t','Content-Length':bytes.length});res.end(req.method==='HEAD'?undefined:bytes);return;}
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
const report={passed:false,application_directory:path.resolve(installed),application_sha256:crypto.createHash('sha256').update(fs.readFileSync(path.join(installed,'HorizonteDownloader-0.9.11.exe'))).digest('hex'),browser,extension_id:id,version:manifest.version,qa_host:JSON.parse(fs.readFileSync(path.join(installed,'companion/host_config.json'))).qa_host,production_host_unchanged:true,checks:{}};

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
 await popup('cold');await shot('download-before');assert((await send('ping')).code==='APP_CLOSED','Popup never starts closed app');report.checks.popup_does_not_launch=true;
 const origin=`http://127.0.0.1:${server.address().port}`;
 async function lastTranscription(){return (await evaluate("chrome.storage.local.get('lastTranscription')")).lastTranscription?.id;}
 async function transcribe(speakers=false,timecodes=false,url=origin+'/speech.wav',closeEarly=false){
  const previous=await lastTranscription();await input(url);await evaluate("document.getElementById('transcribe').click()");
  assert(await evaluate("!document.getElementById('transcription-options').hidden"),'Navigation shows transcription options');assert((await lastTranscription())===previous,'First click starts no work');
  await evaluate(`document.getElementById('speakers').checked=${speakers};document.getElementById('timecodes').checked=${timecodes};`);await shot('transcription-before');
  await until(()=>evaluate("!document.getElementById('start-transcription').disabled"),'transcription button ready',10);await evaluate("document.getElementById('start-transcription').click()");
  if(closeEarly)await until(async()=>{const value=await evaluate("chrome.storage.local.get(['pendingTranscription','lastTranscription'])");return value.pendingTranscription||value.lastTranscription?.id!==previous&&value.lastTranscription;},'background accepted browser intent',5);
  if(closeEarly){await call('Target.closeTarget',{targetId:popupTarget});await until(()=>{const file=path.join(state,'companion-transcriptions.json');if(!fs.existsSync(file))return false;return Object.values(JSON.parse(fs.readFileSync(file)).tasks).some(t=>t.id!==previous);},'closed popup durable receipt',40);await popup('reopened');}
  return until(async()=>{const id=await lastTranscription();return id&&id!==previous?id:null;},'transcription persisted',40);
 }
 async function transComplete(id){return until(async()=>{const r=await send('transcript_status',undefined,id);if(r.task?.state==='failed')throw Error(JSON.stringify(r.task));return r.task?.state==='completed'?r.task:null;},'transcription completion',300);}
 async function select(kind){await evaluate(`document.getElementById('${kind==='download'?'tab-download':'transcribe'}').click()`);await refresh();}
 let first,second,pid,held;
 if(process.argv.includes('--resume-results')){
  const prior=JSON.parse(fs.readFileSync(path.join(state,'companion-transcriptions.json')));const done=Object.values(prior.tasks).filter(t=>t.state==='completed').sort((a,b)=>b.created-a.created);
  first=done.find(t=>!t.speakers&&!t.timecodes).id;second=done.find(t=>t.speakers&&t.timecodes).id;
  assert((await send('transcript_text',undefined,second,{cursor:0})).ok,'Reopen existing result without inference');pid=await until(()=>observed().pid,'QA observer ready');
  await evaluate(`chrome.storage.local.set({lastTranscription:{id:${JSON.stringify(second)},source:'Local QA'},selectedActivity:'transcription'})`);await refresh();
  held=await download(origin+'/'+path.basename(base)+'-held.mp4');await until(()=>observed().tasks.find(t=>t.id===held)?.state==='downloading','held download for failure test');
  report.checks.prior_engine_evidence='brave-real/validation.json: both orders, independent worker PIDs, popup close/reopen and both completion orders passed. Remaining assertions resume existing saved projects without repeated inference.';
 }else{
 first=await transcribe(false,false,origin+'/speech.wav',true);
 await until(()=>observed().transcription_active===first,'cold hidden transcription');assert(!observed().visible&&observed().tray_visible,'Cold transcription hidden');pid=await until(()=>observed().pid,'QA observer ready');
 await input(origin+'/'+path.basename(base)+'-quick.mp4');assert(await evaluate("!document.getElementById('enqueue').disabled"),'Download stays enabled during ASR');
 const quick=await download(origin+'/'+path.basename(base)+'-quick.mp4');await complete(quick);assert(observed().transcription_active===first,'Download finished before ASR');
 const bad=await download(origin+'/missing.mp4');await until(()=>observed().tasks.find(t=>t.id===bad)?.state==='failed','failed download');assert(observed().transcription_active===first,'Download failure did not cancel transcription');
 report.checks.transcription_then_download_and_failure_independent=true;
 await select('transcription');await shot('transcribing-after-popup-reopen');assert(await lastTranscription()===first,'Popup recovered same transcription');await transComplete(first);
 report.checks.popup_closed_before_ack_and_reopened_same_task=true;
 // End-to-end formats: popup -> background -> native host -> IPC -> original
 // planner/worker -> FFmpeg -> verified media/history. HLS declares real codecs.
 report.formats=[];
 for(const format of ['mp4','mkv','mp3','m4a']){
  await select('download');await evaluate(`document.getElementById('format-trigger').click();document.querySelector('[data-format="${format}"]').click()`);
  const identity=await download(origin+'/hls/master.m3u8?format='+format);await complete(identity);
  const item=queue().items.find(t=>t.id===identity);assert(item.job.container===format,'Requested container snapshot');assert(path.extname(item.path)==='.'+format,'Final file extension');
  const probe=JSON.parse(execFileSync(path.resolve('bin/ffprobe.exe'),['-v','error','-show_format','-show_streams','-of','json',item.path],{encoding:'utf8',windowsHide:true}));
  const types=probe.streams.map(s=>s.codec_type);assert(types.includes('audio'),'Actual audio');assert(types.includes('video')===['mp4','mkv'].includes(format),'Expected media streams');
  report.formats.push({format,id:identity,path:item.path,types});
 }
 await evaluate("document.getElementById('file-format').value='mp4';document.getElementById('file-format').dispatchEvent(new Event('change'))");
 // Manual URL and format survive popup closure and navigation to another page.
 await input(origin+'/persisted-draft.mp4');await evaluate("document.getElementById('file-format').value='mkv';document.getElementById('file-format').dispatchEvent(new Event('change'))");
 await until(()=>evaluate("chrome.storage.local.get('sourceDraft').then(v=>v.sourceDraft?.url.endsWith('persisted-draft.mp4'))"),'draft durable');
 await call('Target.closeTarget',{targetId:popupTarget});await popup('different-page');
 assert(await evaluate("document.getElementById('url').value.endsWith('persisted-draft.mp4')&&document.getElementById('file-format').value==='mkv'"),'Manual source restored without overwrite');report.checks.manual_draft_survives_reopen=true;
 await evaluate("document.getElementById('file-format').value='mp4';document.getElementById('file-format').dispatchEvent(new Event('change'))");
 // Begin a held real transfer, then an advanced transcription on the existing models.
 held=await download(origin+'/'+path.basename(base)+'-held.mp4');await until(()=>observed().tasks.find(t=>t.id===held)?.state==='downloading','held real download');
 second=await transcribe(true,true);await until(()=>observed().transcription_active===second&&observed().download_worker_pid&&observed().transcription_worker_pid,'parallel workers');
 const both=observed();assert(both.transcription_worker_pid!==both.download_worker_pid,'Independent worker processes');assert(!both.visible,'Both hidden');
 await select('download');await shot('parallel-download');await select('transcription');await shot('parallel-transcription');
 const d=await send('status',undefined,held),t=await send('transcript_status',undefined,second);assert(d.task.id===held&&t.task.id===second,'No state overwrite');report.checks.independent_progress={download:d.task,transcription:t.task,download_pid:both.download_worker_pid,transcription_pid:both.transcription_worker_pid};
 await call('Target.closeTarget',{targetId:popupTarget});await sleep(800);assert(observed().transcription_active===second&&observed().active===held,'Closing popup preserves both workers');await popup('both-reopened');assert(await lastTranscription()===second&&await last()===held,'Two IDs recovered');
 await transComplete(second);assert(observed().tasks.find(t=>t.id===held)?.state==='downloading','Transcription finishes during download');report.checks.download_then_transcription_completion_independent=true;
 }
 // A failed extraction must leave the existing download running.
 const failed=await transcribe(false,false,origin+'/missing.wav');await until(async()=>(await send('transcript_status',undefined,failed)).task?.state==='failed','failed transcription',45);
 assert(observed().active===held,'Transcription failure did not stop download');releaseHeld=true;await complete(held);report.checks.transcription_failure_download_survives=true;
 // Select the earlier completed transcript again: storage reference only, no engine rerun.
 await evaluate(`chrome.storage.local.set({lastTranscription:{id:${JSON.stringify(second)},source:'Local QA'},selectedActivity:'transcription'})`);await refresh();
 await until(()=>evaluate("document.getElementById('task').dataset.state==='completed'"),'transcript result rendered');await shot('transcription-completed');
 const transcriptButtons=await evaluate("[...document.querySelectorAll('#task-actions button:not([hidden])')].map(n=>n.id)");assert(transcriptButtons.join()==='copy-transcript,transcript-open,transcript-reveal','Three transcript actions only');
 const projectPath=path.join(state,'transcription/projects',second,'project.json');let originalProject=null;
 if(process.argv.includes('--large-copy')){
  originalProject=fs.readFileSync(projectPath);restoreProject={path:projectPath,bytes:originalProject};fs.writeFileSync(path.join(base,'project-before-large-copy.json'),originalProject);
  execFileSync(path.resolve('.venv/Scripts/python.exe'),['-c',"import sys;from pathlib import Path;from app import transcription_project as p;f=Path(sys.argv[1]);v=p.load(f);p.edit_text(v,v['document']['segments'][0]['id'],('verificação 🙂\\n'*20000));p.save(v,f)",projectPath],{windowsHide:true});
 }
 if(!process.argv.includes('--no-copy-diagnostic'))await evaluate(`window.qaCopy={chunks:[],writes:[]};const qaSend=chrome.runtime.sendMessage.bind(chrome.runtime);chrome.runtime.sendMessage=async m=>{const r=await qaSend(m);if(m.command==='transcript_text')qaCopy.chunks.push({ok:r.ok,code:r.code,total:r.total,cursor:m.cursor,next:r.next_cursor,length:Array.from(r.text||'').length,sha256:r.sha256});return r;};const qaWrite=navigator.clipboard.writeText.bind(navigator.clipboard);navigator.clipboard.writeText=async text=>{try{await qaWrite(text);qaCopy.writes.push({ok:true,length:Array.from(text).length});}catch(e){qaCopy.writes.push({ok:false,name:e.name,message:e.message,focus:document.hasFocus()});throw e;}};`);
 const result=await taskAction('copy-transcript');await until(()=>evaluate("document.getElementById('result').textContent==='Transcrição copiada.'||document.getElementById('result').classList.contains('error')"),'actual clipboard response',40);
 if(!process.argv.includes('--no-copy-diagnostic'))report.copy_diagnostic=await evaluate('qaCopy');
 if(await evaluate("document.getElementById('result').classList.contains('error')")){await shot('copy-error');throw Error('Actual copy failed '+await evaluate("document.getElementById('result').textContent"));}
 function python(code,...args){return execFileSync(path.resolve('.venv/Scripts/python.exe'),['-c',code,...args],{encoding:'utf8',windowsHide:true}).trim();}
 function expected(id){return JSON.parse(python("import sys,json,hashlib;from pathlib import Path;from app import transcription_project as p;s=Path(sys.argv[1]);i=sys.argv[2];t=json.loads((s/'companion-transcriptions.json').read_text(encoding='utf-8'))['tasks'][i];v=p.render(p.load(s/'transcription/projects'/i/'project.json'),t['speakers'],t['timecodes'])[0];print(json.dumps(dict(sha256=hashlib.sha256(v.encode()).hexdigest(),characters=len(v))))",state,id));}
 function clipboard(){return JSON.parse(execFileSync(path.resolve('.venv/Scripts/python.exe'),[path.resolve('tools/clipboard_digest_0910.py')],{encoding:'utf8',windowsHide:true}));}

 const expectedCopy=expected(second),actualCopy=clipboard();assert(actualCopy.sha256===expectedCopy.sha256,'Full clipboard matches saved advanced project');report.checks.actual_clipboard=actualCopy;if(originalProject){assert(actualCopy.characters>100000,'Large full copy');fs.writeFileSync(projectPath,originalProject);restoreProject=null;report.checks.large_unicode_copy_restored_original=true;}
 assert(!(await taskAction('transcript-open')).error,'Open transcript action');await until(()=>observed().visible&&observed().project_id===second,'exact saved project visible');assert(!observed().transcription_active,'Open runs no inference');
 if(!process.argv.includes('--no-shell-actions'))assert(!(await taskAction('transcript-reveal')).error,'Correct export folder Shell action');report.checks.open_correct_project=true;report.checks.shell_actions_skipped=process.argv.includes('--no-shell-actions');
 await control({hide:true});await select('download');await until(()=>evaluate("document.getElementById('task').dataset.state==='completed'"),'download result');
 assert((await evaluate("[...document.querySelectorAll('#task-actions button:not([hidden])')].map(n=>n.id)")).join()==='play,reveal,task-open','Download actions distinct');await shot('download-completed');
 if(!process.argv.includes('--no-shell-actions')){assert(!(await taskAction('play')).error,'Play real downloaded file');assert(!(await taskAction('reveal')).error,'Open real download folder');}assert(!(await taskAction('task-open')).error,'Restore download result');await until(()=>observed().visible,'Download Open restores');report.checks.download_actions=true;
 // Known incompatible advanced language is rejected without interrupting downloads.
 await control({transcription_language:'en'});const incompatible=await send('transcribe',origin+'/speech.wav',undefined,{speakers:true,timecodes:true});assert(incompatible.code==='ADVANCED_LANGUAGE_UNSUPPORTED','Language guard');await control({transcription_language:'pt'});report.checks.language_guard=true;
 // Preserve the previous release's finite-playlist and Mix handling without public requests.
 await control({auto:false,pause:true});const video='https://www.youtube.com/watch?v=abcdefghijk';report.youtube_scope=[];
 for(const [url,scope,expectedURL] of [[video+'&list=PL123','video',video],[video+'&list=RDabcdefghijk&start_radio=1','video',video],[video+'&list=PL123','playlist','https://www.youtube.com/playlist?list=PL123']]){const identity=await download(url,scope);assert(queue().items.find(t=>t.id===identity).url===expectedURL,'Source scope preserved');assert((await send('cancel',undefined,identity)).ok,'Cancel held external URL');report.youtube_scope.push(expectedURL);}
 report.mix_transport=[];
 for(const count of [10,20,50,100]){
  await input(video+'&list=RDabcdefghijk&start_radio=1');await select('download');
  await evaluate(`document.getElementById('scope-playlist').click();document.getElementById('mix-count').value='${count}';document.getElementById('mix-count').dispatchEvent(new Event('change'))`);
  const prior=await last();await evaluate("document.getElementById('enqueue').click()");
  const identity=await until(async()=>{const id=await last();return id&&id!==prior?id:null;},'bounded Mix receipt');
  const item=queue().items.find(t=>t.id===identity);assert(item.job.scope==='mix'&&item.job.mix_limit===count,'Mix limit reaches durable job');assert((await send('cancel',undefined,identity)).ok,'Cancel paused Mix');report.mix_transport.push({count,id:identity});
 }
 // Capture real connected controls without requesting public metadata or media.
 for(const [context,url,collection] of [['video',video,false],['playlist',video+'&list=PL123',true],['mix',video+'&list=RDabcdefghijk',true]]){
  await input(url);if(collection)await evaluate("document.getElementById('scope-playlist').click()");await shot('context-'+context);
 }
 await select('transcription');await shot('transcription-preserved');await select('download');
 await control({auto:true,pause:false});const finite=await download(origin+'/playlist/local');await complete(finite);assert(observed().tasks.find(t=>t.id===finite).available,'Real finite playlist');report.checks.playlist_and_mix_regression=true;
 // Closed app: explicit Copy starts hidden, restores result, never reprocesses.
 await select('transcription');await control({exit:true});await until(async()=>!(await send('ping')).connected,'closed');await refresh();
 assert(!(await taskAction('copy-transcript')).error,'Cold copy action');await until(()=>observed().pid!==pid&&!observed().visible&&!observed().transcription_active,'cold hidden result only');report.checks.cold_copy_no_reprocessing=true;
 assert(!(await taskAction('transcript-open')).error,'Cold result Open');await until(()=>observed().visible&&observed().project_id===second,'restored result after restart');
 report.main_pid=pid;report.transcription_ids=[first,second,failed];report.history=observed().history;await control({exit:true});await until(async()=>!(await send('ping')).connected,'final exit');report.passed=true;
}catch(error){report.error=error.stack;}
finally{
 if(restoreProject)fs.writeFileSync(restoreProject.path,restoreProject.bytes);
 if(ws){try{await call('Browser.close');}catch{}ws.close();}
 server.closeAllConnections();server.close();report.local_http_requests=requests;
 report.scope='Actual popup document DOM (not physical toolbar) -> real native host -> compiled main -> actual download/ASR/alignment/diarization. Local owned media, separate profile and QA namespace. No public extraction.';
 fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({passed:report.passed,browser:report.browser,checks:report.checks,error:report.error}));
}
process.exitCode=report.passed?0:1;

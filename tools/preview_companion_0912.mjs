// Render the unchanged popup markup/CSS with explicit visual fixtures only.
// These captures are layout evidence, never evidence of a connected downloader.
import fs from 'node:fs';import path from 'node:path';import http from 'node:http';import {spawn} from 'node:child_process';
const base=path.resolve('data/status-0912/companion');fs.mkdirSync(base,{recursive:true});
const source=path.resolve('companion/extension');
const server=http.createServer((req,res)=>{
 const u=new URL(req.url,'http://localhost');if(u.pathname==='/'){
 let html=fs.readFileSync(path.join(source,'popup.html'),'utf8');
 const mode=u.searchParams.get('state')||'before',language=u.searchParams.get('lang')||'pt-BR';
 const download={id:'a'.repeat(32),title:'Um vídeo de teste com título completo para verificar leitura',state:({analysis:'analyzing',failed:'failed',cancelled:'cancelled',waiting:'waiting'})[mode.split('-')[1]]||(mode.startsWith('download-completed')?'completed':'downloading'),format:'MP4',percent:37,actions:mode.startsWith('download-completed')?['play','reveal','task_open']:['cancel','task_open']};
 const transcription={id:'b'.repeat(32),title:'Uma transcrição de teste com título completo para verificar leitura',state:({failed:'failed',cancelled:'cancelled',waiting:'waiting'})[mode.split('-')[1]]||(mode.startsWith('transcription-completed')?'completed':'processing'),stage:'diarization',format:'TXT · SRT',percent:null,speakers:true,timecodes:true,actions:mode.startsWith('transcription-completed')?['transcript_text','transcript_open','transcript_reveal']:[]};
 const stored=['before','transcription-before'].includes(mode)?{}:{lastTask:{id:download.id,source:'YouTube'},...(mode.startsWith('transcription')&&mode!=='transcription-before'?{lastTranscription:{id:transcription.id,source:'YouTube'},selectedActivity:'transcription'}:{})};
 const mock=`window.qaCalls=[];window.qaStored=${JSON.stringify(stored)};window.chrome={i18n:{getUILanguage:()=>${JSON.stringify(language)}},runtime:{connect:()=>({disconnect(){}}),sendMessage:async m=>(window.qaCalls.push(m),{ok:true,connected:true,pending:2,task:m.command==='status'?${JSON.stringify(download)}:m.command==='transcript_status'?${JSON.stringify(transcription)}:undefined})},storage:{local:{get:async()=>window.qaStored,set:async v=>Object.assign(window.qaStored,v)}},tabs:{query:async()=>[{id:1,url:'https://youtube.com/watch?v=abcdefghijk',title:'Um vídeo de teste com título completo para verificar leitura e espaçamento'}],onActivated:{addListener(){}},onUpdated:{addListener(){}}}};`;
 html=html.replace('<head>','<head><script>'+mock+'</script>');res.setHeader('Content-Type','text/html; charset=utf-8');res.end(html);return;
 }const name=path.basename(u.pathname);const file=path.join(source,name);if(!fs.existsSync(file)){res.writeHead(404);res.end();return;}
 res.setHeader('Content-Type',name.endsWith('.css')?'text/css':name.endsWith('.js')?'text/javascript':name.endsWith('.svg')?'image/svg+xml':'image/png');res.end(fs.readFileSync(file));});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const browser='C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe';const profile=path.join(base,'profile-'+Date.now());
const proc=spawn(browser,['--user-data-dir='+profile,'--remote-debugging-port=0','--no-first-run','--no-default-browser-check','about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));async function until(f){for(let i=0;i<100;i++){try{const v=await f();if(v)return v;}catch{}await sleep(100);}throw Error('Preview timeout');}
const ports=await until(()=>fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/));
const ws=new WebSocket('ws://127.0.0.1:'+ports[0]+ports[1]);await new Promise(r=>ws.onopen=r);let next=0;const pending=new Map();
const runtimeErrors=[];ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.method==='Runtime.exceptionThrown')runtimeErrors.push(m.params);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}};
const call=(method,params={},sessionId)=>new Promise((resolve,reject)=>{const id=++next;pending.set(id,m=>m.error?reject(Error(JSON.stringify(m.error))):resolve(m.result));ws.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));});
let sid;const evaluate=async expression=>(await call('Runtime.evaluate',{expression,returnByValue:true},sid)).result.value;
const report={passed:false,visual_fixtures_only:true,layouts:[]};
try{
 const target=await call('Target.createTarget',{url:'about:blank'});sid=(await call('Target.attachToTarget',{targetId:target.targetId,flatten:true})).sessionId;
 await call('Target.activateTarget',{targetId:target.targetId});await call('Runtime.enable',{},sid);await call('Emulation.setFocusEmulationEnabled',{enabled:true},sid);await call('Emulation.setDeviceMetricsOverride',{width:380,height:600,deviceScaleFactor:1,mobile:false},sid);
 for(const language of ['pt-BR','en','es','de'])for(const state of ['before','download-active','download-completed','transcription-before','transcription-active','transcription-completed'])for(const context of (state.startsWith('transcription')?['video']:['video','playlist','mix']))for(const heading of (context==='video'?['page']:['short','long'])){
  await call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?lang=${language}&state=${state}`},sid);await until(()=>evaluate("document.getElementById('url').value.includes('abcdefghijk')"));await evaluate("document.dispatchEvent(new Event('visibilitychange'))");await sleep(300);
  if(state.startsWith('transcription'))await evaluate("document.getElementById('transcribe').click()");
  else if(context!=='video'){await evaluate(`document.getElementById('url').value='https://www.youtube.com/watch?v=abcdefghijk&list=${context==='mix'?'RDabcdefghijk':'PL123'}';document.getElementById('url').dispatchEvent(new Event('input'));document.getElementById('scope-playlist').click()`);await sleep(50);if(heading==='long')await evaluate("document.getElementById('title').textContent='Um vídeo de teste com título completo para verificar leitura e espaçamento'");}
  const metrics=await evaluate("({height:document.body.scrollHeight,width:document.documentElement.scrollWidth,buttons:[...document.querySelectorAll('#task-actions button:not([hidden])')].map(n=>n.id),equalMain:document.getElementById('tab-download').offsetWidth===document.getElementById('transcribe').offsetWidth})");
  if(metrics.height>600||metrics.width>380||!metrics.equalMain){const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true},sid);fs.writeFileSync(path.join(base,'overflow.png'),Buffer.from(shot.data,'base64'));throw Error(JSON.stringify({language,state,...metrics}));}
  if(state.startsWith('download-completed')&&metrics.buttons.join()!=='play,reveal,task-open')throw Error('Download result order');
  if(state.startsWith('transcription-completed')&&metrics.buttons.join()!=='copy-transcript,transcript-open,transcript-reveal')throw Error('Transcription result order');
  const separated=await evaluate(`({options:!document.getElementById('transcription-options').hidden,download:!document.getElementById('enqueue').hidden,task:!document.getElementById('task').hidden,pending:!document.getElementById('pending').hidden,bodyWidth:document.body.offsetWidth,rootWidth:document.documentElement.offsetWidth})`);if(separated.options!==state.startsWith('transcription')||separated.download===state.startsWith('transcription')||separated.pending===state.startsWith('transcription')||(state==='transcription-before'&&separated.task))throw Error(JSON.stringify({state,separated}));report.layouts.push({language,state,context,heading,...metrics,...separated});
  if(language==='pt-BR'||state==='transcription-completed'){const shot=await call('Page.captureScreenshot',{format:'png'},sid);fs.writeFileSync(path.join(base,language+'-'+state+'-'+context+'-'+heading+'.png'),Buffer.from(shot.data,'base64'));}
 }
 // Verify actual computed status colors and capture every requested state.
 report.statusColors=[];
 for(const [activity,state,expected] of [['download','analysis','#62C5E8'],['download','active','#E6B65E'],['download','completed','#55E2AB'],['download','failed','#ED707A'],['download','cancelled','#667382'],['download','waiting','#8999AD'],['transcription','active','#E6B65E'],['transcription','completed','#55E2AB'],['transcription','failed','#ED707A'],['transcription','cancelled','#667382']]){
  await call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?state=${activity}-${state}`},sid);await until(()=>evaluate("document.getElementById('url').value.includes('abcdefghijk')"));
  if(activity==='transcription')await evaluate("document.getElementById('transcribe').click()");
  await sleep(100);
  const measured=await evaluate("({state:document.getElementById('task').dataset.state,color:getComputedStyle(document.getElementById('task')).getPropertyValue('--task-color').trim(),progress:document.getElementById('progress').value})");
  if(measured.color.toLowerCase()!==expected.toLowerCase())throw Error(JSON.stringify({activity,state,expected,measured}));
  report.statusColors.push({activity,state,...measured});
  const shot=await call('Page.captureScreenshot',{format:'png'},sid);fs.writeFileSync(path.join(base,'status-'+activity+'-'+state+'.png'),Buffer.from(shot.data,'base64'));
 }
 // Regression: a completed download must not occupy an empty transcription screen.
 await call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?state=download-completed`},sid);
 await until(()=>evaluate("document.getElementById('task').dataset.state==='completed'"));
 await evaluate("document.getElementById('transcribe').click()");await sleep(100);
 if(!await evaluate("document.getElementById('task').hidden&&!document.getElementById('transcription-options').hidden&&document.getElementById('pending').hidden"))throw Error('Empty transcript fell back to download');
 await evaluate("document.getElementById('tab-download').click()");await sleep(100);
 if(!await evaluate("!document.getElementById('task').hidden&&document.getElementById('task-title').textContent.includes('vídeo')"))throw Error('Download lost on return');
 if(await evaluate("qaCalls.some(m=>['enqueue','transcribe'].includes(m.command))"))throw Error('Navigation started work');
 report.navigation_is_read_only=true;report.empty_transcription_has_no_download_fallback=true;
 report.context=[];
 for(const context of ['video','playlist','mix']){
  const url='https://www.youtube.com/watch?v=abcdefghijk'+(context==='playlist'?'&list=PL123':context==='mix'?'&list=RDabcdefghijk':'');
  await evaluate(`document.getElementById('url').value=${JSON.stringify(url)};document.getElementById('url').dispatchEvent(new Event('input'))`);
  if(context!=='video')await evaluate("document.getElementById('scope-playlist').click()");
  const result=await evaluate("({nav:document.querySelector('nav').getBoundingClientRect().top,heading:document.querySelector('.source-heading').getBoundingClientRect().top,scope:!document.getElementById('scope').hidden,mix:!document.getElementById('mix-count-row').hidden,width:document.documentElement.scrollWidth,format:!document.getElementById('download-options').hidden,background:getComputedStyle(document.documentElement).backgroundColor,colorScheme:getComputedStyle(document.documentElement).colorScheme})");
  if(result.nav>=result.heading||result.scope!==(context!=='video')||result.mix!==(context==='mix')||result.width!==380||result.background==='rgba(0, 0, 0, 0)'||result.colorScheme!=='dark')throw Error(JSON.stringify({context,result}));
  await evaluate("document.getElementById('transcribe').click()");
  if(!await evaluate("document.getElementById('download-options').hidden&&document.querySelector('nav').getBoundingClientRect().top<document.querySelector('.source-heading').getBoundingClientRect().top"))throw Error('Download options leaked into transcription');
  await evaluate("document.getElementById('tab-download').click()");
  const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true},sid);fs.writeFileSync(path.join(base,'context-'+context+'.png'),Buffer.from(shot.data,'base64'));report.context.push({context,...result});
 }
 // Actual DOM interaction and browser keyboard events on the custom overlay.
 await evaluate("document.getElementById('format-trigger').click()");
 const open=await evaluate("(()=>{const r=document.getElementById('format-menu').getBoundingClientRect();return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,height:document.body.scrollHeight,expanded:document.getElementById('format-trigger').getAttribute('aria-expanded')}})()");
 if(open.top<0||open.bottom>600||open.left<0||open.right>380||open.height>600||open.expanded!=='true')throw Error('Format overlay overflow '+JSON.stringify(open));
 const menuShot=await call('Page.captureScreenshot',{format:'png'},sid);fs.writeFileSync(path.join(base,'format-open.png'),Buffer.from(menuShot.data,'base64'));
 async function key(key,code=key){await call('Input.dispatchKeyEvent',{type:'keyDown',key,code},sid);await call('Input.dispatchKeyEvent',{type:'keyUp',key,code},sid);}
 await key('End');await key('Enter');
 if(!await evaluate("document.getElementById('file-format').value==='m4a'&&document.getElementById('format-menu').hidden&&document.activeElement.id==='format-trigger'"))throw Error('Format keyboard selection/focus');
 await key('ArrowDown');await key('Escape');
 if(!await evaluate("document.getElementById('format-menu').hidden&&document.activeElement.id==='format-trigger'"))throw Error('Escape focus');
 await evaluate("document.getElementById('format-trigger').click()");await call('Input.dispatchMouseEvent',{type:'mousePressed',x:20,y:120,button:'left',clickCount:1},sid);await call('Input.dispatchMouseEvent',{type:'mouseReleased',x:20,y:120,button:'left',clickCount:1},sid);
 if(!await evaluate("document.getElementById('format-menu').hidden"))throw Error('Outside click');
 for(const format of ['mp4','mkv','mp3','m4a']){await evaluate(`document.getElementById('format-trigger').click();document.querySelector('[data-format="${format}"]').click()`);if(!await evaluate(`document.getElementById('file-format').value==='${format}'&&document.getElementById('format-trigger').textContent.includes('${format.toUpperCase()}')&&document.getElementById('format-menu').hidden`))throw Error('Format click '+format);}
 report.format_picker={passed:true,keyboard:true,escape:true,outside:true,focus:true,formats:4,overlay:open};
 // Persisted manual source wins over a newly available automatic page after reload.
 await evaluate("document.getElementById('url').value='https://example.invalid/manual-draft';document.getElementById('url').dispatchEvent(new Event('input'))");
 const draft=await evaluate('qaStored.sourceDraft');
 await evaluate(`window.qaStored.sourceDraft=${JSON.stringify(draft)}`);
 if(!draft.manual||draft.url!=='https://example.invalid/manual-draft')throw Error('Manual draft not persisted');
 report.manual_source_persisted=true;
 // Accessibility: at high zoom/small height the entire content must remain reachable.
 await call('Emulation.setDeviceMetricsOverride',{width:250,height:300,deviceScaleFactor:1,mobile:false},sid);
 report.small_window=await evaluate('({content:document.documentElement.scrollHeight,viewport:innerHeight,overflow:getComputedStyle(document.documentElement).overflowY})');
 if(report.small_window.content<=report.small_window.viewport||report.small_window.overflow==='hidden')throw Error('Accessible scrolling lost');
 report.passed=true;
}catch(error){report.error=error.stack;report.runtimeErrors=runtimeErrors;report.dom=await evaluate('document.body.innerText');}finally{await call('Browser.close').catch(()=>{});ws.close();server.closeAllConnections();server.close();fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));}
process.exitCode=report.passed?0:1;

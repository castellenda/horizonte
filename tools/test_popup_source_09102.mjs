// Render the unchanged popup markup/CSS with explicit visual fixtures only.
// These captures are layout evidence, never evidence of a connected downloader.
import fs from 'node:fs';import path from 'node:path';import http from 'node:http';import {spawn} from 'node:child_process';
const base=path.resolve('data/companion-09102/source-events');fs.mkdirSync(base,{recursive:true});
const source=path.resolve('companion/extension');
const server=http.createServer((req,res)=>{
 const u=new URL(req.url,'http://localhost');if(u.pathname==='/'){
 let html=fs.readFileSync(path.join(source,'popup.html'),'utf8');
html=html.replace('<head>','<head><script>'+`window.qa={tab:{id:1,url:'https://www.youtube.com/watch?v=abcdefghijk',title:'First video'},activated:[],updated:[]};window.chrome={i18n:{getUILanguage:()=> 'pt-BR'},runtime:{connect:()=>({disconnect(){}}),sendMessage:async()=>({ok:true,code:'APP_CLOSED',connected:false})},storage:{local:{get:async()=>({}),set:async()=>{}}},tabs:{query:async()=>[qa.tab],onActivated:{addListener:f=>qa.activated.push(f)},onUpdated:{addListener:f=>qa.updated.push(f)}}};`+'</script>');
res.setHeader('Content-Type','text/html; charset=utf-8');res.end(html);return;
 }const name=path.basename(u.pathname);const file=path.join(source,name);if(!fs.existsSync(file)){res.writeHead(404);res.end();return;}
 res.setHeader('Content-Type',name.endsWith('.css')?'text/css':name.endsWith('.js')?'text/javascript':name.endsWith('.svg')?'image/svg+xml':'image/png');res.end(fs.readFileSync(file));});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const browser='C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe';const profile=path.join(base,'profile-'+Date.now());
const proc=spawn(browser,['--user-data-dir='+profile,'--remote-debugging-port=0','--no-first-run','--no-default-browser-check','about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));async function until(f){for(let i=0;i<100;i++){try{const v=await f();if(v)return v;}catch{}await sleep(100);}throw Error('Preview timeout');}
const ports=await until(()=>fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/));
const ws=new WebSocket('ws://127.0.0.1:'+ports[0]+ports[1]);await new Promise(r=>ws.onopen=r);let next=0;const pending=new Map();
ws.onmessage=e=>{const m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}};
const call=(method,params={},sessionId)=>new Promise((resolve,reject)=>{const id=++next;pending.set(id,m=>m.error?reject(Error(JSON.stringify(m.error))):resolve(m.result));ws.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));});
let sid;const evaluate=async expression=>(await call('Runtime.evaluate',{expression,returnByValue:true},sid)).result.value;
const report={passed:false,browser_api_simulation_only:true,cases:[]};
try{
 const target=await call('Target.createTarget',{url:'about:blank'});sid=(await call('Target.attachToTarget',{targetId:target.targetId,flatten:true})).sessionId;
 await call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/`},sid);
 const value=()=>evaluate("document.getElementById('url').value");
 await until(async()=>await value()==='https://www.youtube.com/watch?v=abcdefghijk');report.cases.push('initial active page');
 await evaluate("qa.tab.url='https://www.youtube.com/watch?v=lmnopqrstuv&list=PL123';qa.tab.title='Second video';qa.updated.forEach(f=>f(1,{url:qa.tab.url}))");
 await until(async()=>(await value()).includes('lmnopqrstuv'));if(!await evaluate("!document.getElementById('scope').hidden"))throw Error('Missing scope choice');report.cases.push('same-tab SPA URL update');
 await evaluate("document.getElementById('url').focus();document.getElementById('url').select()");await call('Input.insertText',{text:'https://example.invalid/manual'},sid);
 await evaluate("qa.tab={id:2,url:'https://example.invalid/automatic',title:'Another tab'};qa.activated.forEach(f=>f({tabId:2}))");await sleep(200);
 if(await value()!=='https://example.invalid/manual')throw Error('Typed URL overwritten');report.cases.push('manual input survives tab change');
 await evaluate("document.getElementById('use-page').click()");await until(async()=>await value()==='https://example.invalid/automatic');report.cases.push('explicit return to active page');
 await evaluate("qa.tab={id:3,url:'chrome://newtab',title:'New tab'};qa.activated.forEach(f=>f({tabId:3}))");await until(async()=>await value()==='https://example.invalid/automatic');
 if(await value()!=='https://example.invalid/automatic')throw Error('Focus lost selected URL');report.cases.push('unreadable focused page retains selected automatic URL');
 await evaluate("qa.tab={id:4,url:'https://www.youtube.com/watch?v=abcdefghijk&list=RDabcdefghijk',title:'Mix'};qa.activated.forEach(f=>f({tabId:4}))");await until(async()=>(await value()).includes('RDabcdefghijk'));
 if(!await evaluate("!document.getElementById('scope-playlist').disabled&&document.getElementById('scope-video').getAttribute('aria-pressed')==='true'"))throw Error('Mix default scope');report.cases.push('Mix defaults to current video; enumeration requires explicit selection');
 await evaluate("qa.tab.url='https://www.youtube.com/watch?v=lmnopqrstuv';qa.updated.forEach(f=>f(4,{url:qa.tab.url}))");await until(async()=>(await value()).endsWith('lmnopqrstuv'));
 if(!await evaluate("document.getElementById('scope').hidden&&!document.getElementById('enqueue').disabled"))throw Error('Source did not recover');report.cases.push('ordinary page recovers after Mix');
 report.passed=true;
}catch(error){report.error=error.stack;}finally{await call('Browser.close').catch(()=>{});ws.close();server.closeAllConnections();server.close();fs.writeFileSync(path.join(base,'validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));}
process.exitCode=report.passed?0:1;

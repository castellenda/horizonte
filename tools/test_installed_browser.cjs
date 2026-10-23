const fs=require('fs'),path=require('path'),cp=require('child_process');
const root=process.cwd(),o=path.join(root,'data','rc4-installed-tests'),installed=path.join(path.dirname(root),'Builds-e-Instaladores','Teste-RC4');
const locations=[path.join(process.env.PROGRAMFILES,'BraveSoftware','Brave-Browser','Application','brave.exe'),path.join(process.env.LOCALAPPDATA,'BraveSoftware','Brave-Browser','Application','brave.exe')];
const exe=locations.find(p=>fs.existsSync(p));if(!exe)throw Error('Brave not found');
const profile=path.join(o,'brave-clean-profile-3');if(fs.existsSync(profile))throw Error('Fresh profile required');
const extension=path.join(installed,'companion','extension');
const processBrowser=cp.spawn(exe,['--headless=new','--no-first-run','--disable-default-apps','--remote-debugging-port=0','--user-data-dir='+profile,'--disable-extensions-except='+extension,'--load-extension='+extension,'about:blank'],{stdio:'ignore',windowsHide:true});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{let ws,report={passed:false,profile,extension,nativeRegistryChanged:false,fullNativePopupTest:'pending: production registry belongs to developer install; not replaced'};
try{let port;for(let n=0;n<100;n++){try{port=Number(fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').split('\n')[0]);break;}catch{await sleep(200);}}
if(!port)throw Error('No private browser CDP');
let worker;for(let n=0;n<50;n++){let targets=await (await fetch('http://127.0.0.1:'+port+'/json')).json();worker=targets.find(t=>t.type==='service_worker'&&t.url.includes('/background.js'));if(worker)break;await sleep(200);}
if(!worker)throw Error('Extension worker was not loaded');
ws=new WebSocket(worker.webSocketDebuggerUrl);await new Promise((res,rej)=>{ws.onopen=res;ws.onerror=rej;});
let id=0;const pending=new Map();ws.onmessage=e=>{let x=JSON.parse(e.data);if(pending.has(x.id)){pending.get(x.id)(x);pending.delete(x.id);}};
function call(method,params={}){return new Promise(resolve=>{let n=++id;pending.set(n,resolve);ws.send(JSON.stringify({id:n,method,params}));});}
let result=await call('Runtime.evaluate',{expression:'(async()=>({id:chrome.runtime.id,manifest:chrome.runtime.getManifest(),host:await (await fetch(chrome.runtime.getURL("native-target.js"))).text()}))()',awaitPromise:true,returnByValue:true});
report.raw=result;report.worker={url:worker.url,type:worker.type};report.identity=result.result?.result?.value;if(!report.identity)throw Error(JSON.stringify(result));
if(report.identity.id!=='mngcnjnknimoicjclmkmmkphgekjpepb'||report.identity.manifest.version!=='1.0.0.4'||!/^export const host=.?com\.horizonte\.downloader.?;?\s*$/.test(report.identity.host))throw Error('Identity mismatch');
report.passed=true;await call('Browser.close');
}catch(e){report.error=String(e);}finally{if(ws)ws.close();if(processBrowser.exitCode===null)processBrowser.kill();fs.writeFileSync(path.join(o,'browser-identity.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));process.exitCode=report.passed?0:1;}
})();

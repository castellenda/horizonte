import {t,validUrl} from './messages.js';
import {host} from './native-target.js';
import {downloadURL} from './source.js';
const commands=new Set(['ping','enqueue','open','status','cancel','retry','reveal','play','task_open']);
const reads=new Set(['ping','status']);
const mutations=new Set(['enqueue','open','cancel','retry','reveal','play','task_open']);
let popupCount=0,native=null;const outstanding=new Map();let serial=Promise.resolve();
function drop(){const port=native;native=null;if(port)try{port.disconnect();}catch{}for(const entry of outstanding.values()){clearTimeout(entry.timer);entry.reject(new Error('DISCONNECTED'));}outstanding.clear();}
function nativePort(){
  if(native)return native;const port=chrome.runtime.connectNative(host);native=port;
  port.onMessage.addListener(result=>{const entry=outstanding.get(result?.id);if(entry){clearTimeout(entry.timer);outstanding.delete(result.id);entry.resolve(result);}});
  port.onDisconnect.addListener(()=>{if(native===port){void chrome.runtime.lastError;drop();}});return port;
}
async function send(request){
  if(popupCount){return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{outstanding.delete(request.id);reject(new Error('TIMEOUT'));},20000);outstanding.set(request.id,{resolve,reject,timer});try{nativePort().postMessage(request);}catch(error){clearTimeout(timer);outstanding.delete(request.id);reject(error);}});}
  let timer;try{return await Promise.race([chrome.runtime.sendNativeMessage(host,request),new Promise((_,reject)=>{timer=setTimeout(()=>reject(new Error('TIMEOUT')),20000);})]);}finally{clearTimeout(timer);}
}
async function execute(command,url,task_id){
  if(!commands.has(command))return {ok:false,code:'INVALID_COMMAND'};
  const isUrl=['enqueue','open'].includes(command),isTask=!isUrl&&command!=='ping';
  if(isUrl&&!validUrl(url))return {ok:false,code:'INVALID_URL'};
  if(isTask&&!/^[a-f0-9]{32}$/.test(task_id||''))return {ok:false,code:'INVALID_ID'};
  if(command==='enqueue'){const selected=downloadURL(url);if(!selected)return {ok:false,code:'MIX_UNSUPPORTED'};url=selected;}
  const stored=await chrome.storage.local.get(['pending','lastTask']);
  const same=stored.pending?.command===command&&stored.pending?.url===url&&stored.pending?.task_id===task_id&&Date.now()/1000-stored.pending.created<604800;
  const request=mutations.has(command)&&same?stored.pending:{v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),command,...(isUrl?{url}:{}),...(isTask?{task_id}:{})};
  if(mutations.has(command))await chrome.storage.local.set({pending:request});
  let result;try{result=await send(request);}catch{return {ok:false,code:'HOST_ERROR',retryable:true};}
  if(result?.v!==1||result.id!==request.id)return {ok:false,code:'PROTOCOL_VERSION'};
  if(result.ok&&mutations.has(command)&&(!result.connected||!Number.isInteger(result.pending)))return {ok:false,code:'PROTOCOL_VERSION'};
  if(result.ok&&['enqueue','retry'].includes(command)){
    if(!Array.isArray(result.task_ids)||!result.task_ids.length||!result.task_ids.every(x=>/^[a-f0-9]{32}$/.test(x)))return {ok:false,code:'PROTOCOL_VERSION'};
    await chrome.storage.local.set({lastTask:{id:result.task_ids[0],source:isUrl?new URL(url).origin:stored.lastTask?.source||'',at:Date.now()}});
  }
  // Keep the same id only for uncertain delivery; definitive rejection must
  // not poison later attempts or a different URL. Serial rejects also recover.
  if(mutations.has(command)&&(result.ok||!['HOST_ERROR','APP_START_TIMEOUT','APP_EXITING'].includes(result.code)))await chrome.storage.local.remove('pending');
  return result;
}
const authorized=sender=>sender.id===chrome.runtime.id&&sender.url?.startsWith(chrome.runtime.getURL('popup.html'));
chrome.runtime.onConnect.addListener(port=>{if(port.name!=='companion-popup'||!authorized(port.sender)){port.disconnect();return;}popupCount++;port.onDisconnect.addListener(()=>{popupCount=Math.max(0,popupCount-1);if(!popupCount)drop();});});
chrome.runtime.onMessage.addListener((message,sender,reply)=>{
  if(!authorized(sender)){reply({ok:false,code:'INVALID_ORIGIN'});return false;}
  const run=()=>execute(message.command,message.url,message.task_id);
  const result=reads.has(message.command)?run():(serial=serial.catch(()=>{}).then(run));
  result.then(reply).catch(()=>reply({ok:false,code:'HOST_ERROR'}));return true;
});
async function menu(){await chrome.contextMenus.removeAll();chrome.contextMenus.create({id:'horizonte-send',title:t('context'),contexts:['link'],targetUrlPatterns:['http://*/*','https://*/*']});}
chrome.runtime.onInstalled.addListener(menu);chrome.runtime.onStartup.addListener(menu);
chrome.contextMenus.onClicked.addListener(info=>{
  if(info.menuItemId!=='horizonte-send')return;
  serial=serial.catch(()=>{}).then(async()=>{const result=await execute('enqueue',info.linkUrl);await chrome.action.setBadgeText({text:result.ok?'OK':'!'});await chrome.action.setBadgeBackgroundColor({color:result.ok?'#24765f':'#9c4a52'});await chrome.action.setTitle({title:result.ok?t('accepted'):t(result.code)});});
});

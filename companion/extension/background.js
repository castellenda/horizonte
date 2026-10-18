import {t,validUrl} from './messages.js';
const host='com.horizonte.downloader';
const make=(command,url)=>({v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),command,...(url?{url}:{} )});
async function send(request){
  let timer;try{return await Promise.race([chrome.runtime.sendNativeMessage(host,request),new Promise((_,reject)=>{timer=setTimeout(()=>reject(new Error('TIMEOUT')),20000);})]);}finally{clearTimeout(timer);}
}
async function execute(command,url,retry=false){
  if(!['ping','enqueue','open'].includes(command)||command!=='ping'&&!validUrl(url))return {ok:false,code:'INVALID_URL'};
  const {pending}=await chrome.storage.local.get('pending');
  const request=command!=='ping'&&pending&&pending.command===command&&pending.url===url&&Date.now()/1000-pending.created<604800?pending:make(command,url);
  if(command!=='ping')await chrome.storage.local.set({pending:request});
  let response;try{response=await send(request);}catch{return {ok:false,code:'HOST_ERROR',retryable:true};}
  if(response?.v!==1||response.id!==request.id)return {ok:false,code:'PROTOCOL_VERSION'};
  if(response.ok&&command!=='ping'&&(!response.connected||!Number.isInteger(response.pending)||command==='enqueue'&&(!Array.isArray(response.task_ids)||!response.task_ids.length)))return {ok:false,code:'PROTOCOL_VERSION'};
  if(command!=='ping'&&response.ok){await chrome.storage.local.remove('pending');await chrome.storage.session.set({lastResult:{ok:true,code:response.code,pending:response.pending}});}
  return response;
}
chrome.runtime.onMessage.addListener((message,sender,reply)=>{
  if(sender.id!==chrome.runtime.id||!sender.url?.startsWith(chrome.runtime.getURL('popup.html'))){reply({ok:false,code:'INVALID_ORIGIN'});return false;}
  execute(message.command,message.url,message.retry).then(reply).catch(()=>reply({ok:false,code:'HOST_ERROR'}));return true;
});
async function menu(){await chrome.contextMenus.removeAll();chrome.contextMenus.create({id:'horizonte-send',title:t('context'),contexts:['link'],targetUrlPatterns:['http://*/*','https://*/*']});}
chrome.runtime.onInstalled.addListener(menu);chrome.runtime.onStartup.addListener(menu);
chrome.contextMenus.onClicked.addListener(async(info)=>{
  if(info.menuItemId!=='horizonte-send')return;
  const result=await execute('enqueue',info.linkUrl);await chrome.storage.session.set({lastResult:{ok:result.ok,code:result.code,pending:result.pending}});
  await chrome.action.setBadgeText({text:result.ok?'OK':'!'});await chrome.action.setBadgeBackgroundColor({color:result.ok?'#24765f':'#9c4a52'});
  await chrome.action.setTitle({title:result.ok?t('accepted'):t(result.code)});
});

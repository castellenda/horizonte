import {t,validUrl} from './messages.js';
import {host} from './native-target.js';
import {downloadURL,describeSource} from './source.js';
const commands=new Set(['ping','set_theme','enqueue','open','status','cancel','retry','reveal','play','task_open','transcribe','transcript_status','transcript_text','transcript_open','transcript_reveal','save_images','images_status','images_reveal']);
const reads=new Set(['ping','set_theme','status','transcript_status','transcript_text','images_status']);
const mutations=new Set(['enqueue','open','cancel','retry','reveal','play','task_open','transcribe','transcript_open','transcript_reveal','save_images','images_reveal']);
let popupCount=0,native=null;const outstanding=new Map();let serial=Promise.resolve(),transcriptionSerial=Promise.resolve();
function drop(){const port=native;native=null;if(port)try{port.disconnect();}catch{}for(const entry of outstanding.values()){clearTimeout(entry.timer);entry.reject(new Error('DISCONNECTED'));}outstanding.clear();}
function nativePort(){
  if(native)return native;const port=chrome.runtime.connectNative(host);native=port;
  port.onMessage.addListener(result=>{const entry=outstanding.get(result?.id);if(entry){clearTimeout(entry.timer);outstanding.delete(result.id);entry.resolve(result);if(!popupCount&&!outstanding.size)drop();}});
  port.onDisconnect.addListener(()=>{if(native===port){void chrome.runtime.lastError;drop();}});return port;
}
async function send(request){
  if(popupCount){return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{outstanding.delete(request.id);reject(new Error('TIMEOUT'));},20000);outstanding.set(request.id,{resolve,reject,timer});try{nativePort().postMessage(request);}catch(error){clearTimeout(timer);outstanding.delete(request.id);reject(error);}});}
  let timer;try{return await Promise.race([chrome.runtime.sendNativeMessage(host,request),new Promise((_,reject)=>{timer=setTimeout(()=>reject(new Error('TIMEOUT')),20000);})]);}finally{clearTimeout(timer);}
}
async function execute(command,url,task_id,options={}){
  if(!commands.has(command))return {ok:false,code:'INVALID_COMMAND'};
  const isUrl=['enqueue','open','transcribe','save_images'].includes(command),isTask=!isUrl&&!['ping','set_theme'].includes(command);
  if(isUrl&&!validUrl(url))return {ok:false,code:'INVALID_URL'};
  if(isTask&&!/^[a-f0-9]{32}$/.test(task_id||''))return {ok:false,code:'INVALID_ID'};
  if(command!=='enqueue'&&options.height!==undefined)return {ok:false,code:'INVALID_MESSAGE'};
  if(command==='enqueue'){
    if(options.height!==undefined&&options.height!==null&&(!Number.isInteger(options.height)||![2160,1440,1080,720,480,360].includes(options.height)))return {ok:false,code:'INVALID_MESSAGE'};
    const type=options.download_type||'video';
    if(!['video','playlist','mix'].includes(type)||options.format!==undefined&&!['mp4','mkv','mp3','m4a'].includes(options.format)||type==='mix'&&![10,20,50,100].includes(options.mix_limit)||type!=='mix'&&options.mix_limit!==undefined)return {ok:false,code:'INVALID_MESSAGE'};
    // v1.0.4: optional clip in whole seconds (all three or none), single videos only
    const clipKeys=['clip_start','clip_end','clip_duration'].filter(k=>options[k]!==undefined);
    if(clipKeys.length&&(clipKeys.length!==3||type!=='video'||!clipKeys.every(k=>Number.isInteger(options[k]))||!(0<=options.clip_start&&options.clip_start<options.clip_end&&options.clip_end<=options.clip_duration&&options.clip_duration<=172800)))return {ok:false,code:'INVALID_MESSAGE'};
    const selected=downloadURL(url,type);if(!selected)return {ok:false,code:'MIX_UNSUPPORTED'};url=selected;
  }
  // v1.0.5: photos of an Instagram post, collected in this browser (addresses only, never cookies)
  const imageAddress=v=>{try{const u=new URL(v);return typeof v==='string'&&v.length<=4096&&u.protocol==='https:'&&!u.username&&!u.password&&(u.hostname.endsWith('.cdninstagram.com')||u.hostname.endsWith('.fbcdn.net'));}catch{return false;}};
  if(command==='save_images'&&(!Array.isArray(options.images)||!options.images.length||options.images.length>20||!options.images.every(imageAddress)||options.author!==undefined&&!/^[A-Za-z0-9._]{0,64}$/.test(options.author)||options.video_indexes!==undefined&&(!Array.isArray(options.video_indexes)||!options.video_indexes.every(i=>Number.isInteger(i)&&i>=1&&i<=options.images.length))))return {ok:false,code:'INVALID_MESSAGE'};
  if(command==='set_theme'&&!['light','dark','pink'].includes(options.theme))return {ok:false,code:'INVALID_MESSAGE'};
  if(command==='transcribe'){
    url=describeSource(url).video;
    if(!url)return {ok:false,code:'INDIVIDUAL_VIDEO_REQUIRED'};
    if(typeof options.speakers!=='boolean'||typeof options.timecodes!=='boolean')return {ok:false,code:'INVALID_MESSAGE'};
    if(options.speakers_expected!==undefined&&![0,1,2,3,4].includes(options.speakers_expected))return {ok:false,code:'INVALID_MESSAGE'};
  }
  const transcription=command==='transcribe'||command.startsWith('transcript_');
  const pendingKey=transcription?'pendingTranscription':'pendingDownload';
  const stored=await chrome.storage.local.get([pendingKey,'pending','lastTask']);
  const extras=command==='enqueue'?{...(options.format?{format:options.format}:{}),...(options.height!==undefined?{height:options.height}:{}),...(options.download_type?{download_type:options.download_type}:{}),...(options.mix_limit?{mix_limit:options.mix_limit}:{}),...(options.clip_start!==undefined?{clip_start:options.clip_start,clip_end:options.clip_end,clip_duration:options.clip_duration}:{})}:command==='set_theme'?{theme:options.theme}:command==='transcribe'?{speakers:options.speakers,timecodes:options.timecodes,...(options.speakers&&options.speakers_expected!==undefined?{speakers_expected:options.speakers_expected}:{})}:command==='save_images'?{images:options.images,...(options.video_indexes?.length?{video_indexes:options.video_indexes}:{}),...(options.author?{author:options.author}:{})}:command==='transcript_text'?{cursor:options.cursor??0,...(options.copy_token?{copy_token:options.copy_token}:{})}:{};
  const payload={command,...(isUrl?{url}:{}),...(isTask?{task_id}:{}),...extras};
  const pending=stored[pendingKey]||(!transcription?stored.pending:null);
  const same=pending&&JSON.stringify(Object.fromEntries(Object.keys(payload).sort().map(k=>[k,payload[k]])))===JSON.stringify(Object.fromEntries(Object.keys(pending).filter(k=>!['id','v','created'].includes(k)).sort().map(k=>[k,pending[k]])))&&Date.now()/1000-pending.created<604800;
  const request=mutations.has(command)&&same?pending:{v:1,id:crypto.randomUUID().replaceAll('-',''),created:Math.floor(Date.now()/1000),...payload};
  if(mutations.has(command))await chrome.storage.local.set({[pendingKey]:request});
  let result;try{result=await send(request);}catch{return {ok:false,code:'HOST_ERROR',retryable:true};}
  if(result?.v!==1||result.id!==request.id)return {ok:false,code:'PROTOCOL_VERSION'};
  if(result.ok&&mutations.has(command)&&(!result.connected||!Number.isInteger(result.pending)))return {ok:false,code:'PROTOCOL_VERSION'};
  if(result.ok&&['enqueue','retry'].includes(command)){
    if(!Array.isArray(result.task_ids)||!result.task_ids.length||!result.task_ids.every(x=>/^[a-f0-9]{32}$/.test(x)))return {ok:false,code:'PROTOCOL_VERSION'};
    await chrome.storage.local.set({lastTask:{id:result.task_ids[0],source:isUrl?new URL(url).origin:stored.lastTask?.source||'',url:isUrl?url:stored.lastTask?.url||'',at:Date.now()}});  // v1.0.6: url = the page whose button shows the progress
  }
  if(result.ok&&command==='transcribe'){
    if(!/^[a-f0-9]{32}$/.test(result.task_id||'')||result.persisted!==true)return {ok:false,code:'PROTOCOL_VERSION'};
    await chrome.storage.local.set({lastTranscription:{id:result.task_id,source:new URL(url).origin,at:Date.now()}});
  }
  // Keep the same id only for uncertain delivery; definitive rejection must
  // not poison later attempts or a different URL. Serial rejects also recover.
  if(mutations.has(command)&&(result.ok||!['HOST_ERROR','APP_START_TIMEOUT','APP_EXITING'].includes(result.code)))await chrome.storage.local.remove(transcription?[pendingKey]:[pendingKey,'pending']);
  return result;
}
async function recoverReceipts(){
  const stored=await chrome.storage.local.get(['pendingDownload','pendingTranscription','pending']);
  for(const key of ['pendingDownload','pendingTranscription']){
    const request=stored[key]||(key==='pendingDownload'?stored.pending:null);
    if(!request||!['enqueue','retry','transcribe'].includes(request.command)||Date.now()/1000-request.created>=604800)continue;
    const run=()=>execute(request.command,request.url,request.task_id,request);
    if(key==='pendingDownload')serial=serial.catch(()=>{}).then(run);else transcriptionSerial=transcriptionSerial.catch(()=>{}).then(run);
  }
}
const authorized=sender=>sender.id===chrome.runtime.id&&sender.url?.split('?')[0]===chrome.runtime.getURL('popup.html');
chrome.runtime.onConnect.addListener(port=>{if(port.name!=='companion-popup'||!authorized(port.sender)){port.disconnect();return;}popupCount++;void recoverReceipts();port.onDisconnect.addListener(()=>{popupCount=Math.max(0,popupCount-1);if(!popupCount&&!outstanding.size)drop();});});
chrome.runtime.onMessage.addListener((message,sender,reply)=>{
  if(!authorized(sender)){reply({ok:false,code:'INVALID_ORIGIN'});return false;}
  const run=()=>execute(message.command,message.url,message.task_id,message);
  const result=reads.has(message.command)?run():message.command==='transcribe'||message.command?.startsWith('transcript_')?(transcriptionSerial=transcriptionSerial.catch(()=>{}).then(run)):(serial=serial.catch(()=>{}).then(run));
  result.then(reply).catch(()=>reply({ok:false,code:'HOST_ERROR'}));return true;
});
async function menu(){await chrome.contextMenus.removeAll();chrome.contextMenus.create({id:'horizonte-send',title:t('context'),contexts:['link'],targetUrlPatterns:['http://*/*','https://*/*']});}
chrome.runtime.onInstalled.addListener(menu);chrome.runtime.onStartup.addListener(menu);
chrome.contextMenus.onClicked.addListener(info=>{
  if(info.menuItemId!=='horizonte-send')return;
  serial=serial.catch(()=>{}).then(async()=>{const result=await execute('enqueue',info.linkUrl);await chrome.action.setBadgeText({text:result.ok?'OK':'!'});await chrome.action.setBadgeBackgroundColor({color:result.ok?'#24765f':'#9c4a52'});await chrome.action.setTitle({title:result.ok?t('accepted'):t(result.code)});});
});

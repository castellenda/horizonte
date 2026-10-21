import {t,validUrl} from './messages.js';
document.documentElement.lang=chrome.i18n.getUILanguage();
for(const node of document.querySelectorAll('[data-i18n]'))node.textContent=t(node.dataset.i18n);
const $=id=>document.getElementById(id);const life=chrome.runtime.connect({name:'companion-popup'});
let current='',tracked=null,busy=false,polling=false,timer=null,lastAction=null,terminal=false,feedbackUntil=0;
const taskButtons=['reveal','play','redownload','cancel','details'];
function buttons(enabled){$('enqueue').disabled=!enabled||!validUrl(current);$('open').disabled=!enabled||!validUrl(current);for(const id of taskButtons)$(id).disabled=!enabled;}
function connection(result){const yes=result?.connected===true;$('connection').textContent=t(yes?'connected':result?.code==='APP_CLOSED'?'closed':'missing');$('connection').className=yes?'connected':'';$('pending').textContent=yes&&Number.isInteger(result.pending)?t('pending')+result.pending:'';return yes;}
async function send(command,url,task_id){try{return await chrome.runtime.sendMessage({command,...(url?{url}:{}),...(task_id?{task_id}:{})});}catch{return {ok:false,code:'HOST_ERROR'};}}
function render(task){
  if(task.id!==tracked?.id)return;
  $('task').hidden=false;$('task-title').textContent=task.title||t('taskFallback');$('task-source').textContent=tracked.source||'';
  $('thumbnail').src=/^data:image\/png;base64,[a-zA-Z0-9+/=]+$/.test(task.thumbnail||'')?task.thumbnail:'logo.svg';
  $('state').textContent=t(task.state);$('state').className=task.state==='failed'?'failed':'';$('task').dataset.state=task.state;
  const metadata=[task.format,task.resolution?task.resolution+'p':'',task.size_bytes?new Intl.NumberFormat(chrome.i18n.getUILanguage(),{maximumFractionDigits:1}).format(task.size_bytes/1048576)+' MB':''];$('metadata').textContent=metadata.filter(Boolean).join(' · ');
  terminal=['completed','failed','cancelled'].includes(task.state);$('progress-row').hidden=terminal||['waiting','pending_analysis'].includes(task.state);
  if(typeof task.percent==='number'&&Number.isFinite(task.percent)){$('progress').value=task.percent;$('percent').textContent=Math.floor(task.percent)+'%';}else{$('progress').removeAttribute('value');$('percent').textContent='';}
  $('task-error').textContent=task.missing?t('FILE_UNAVAILABLE'):task.error?t(task.error):'';
  const allowed=new Set(task.actions||[]);for(const [id,action] of [['reveal','reveal'],['play','play'],['redownload','retry'],['cancel','cancel'],['details','task_open']])$(id).hidden=!allowed.has(action);
  $('redownload').textContent=t(task.state==='failed'||task.state==='cancelled'?'retry':'redownload');
  if(task.state==='completed'&&task.available&&Date.now()>feedbackUntil){$('result').textContent=t('finished');$('result').className='';}
}
async function refresh(){
  clearTimeout(timer);
  if(!busy&&!polling&&!document.hidden){polling=true;try{
    const stored=await chrome.storage.local.get('lastTask');tracked=stored.lastTask||null;
    const result=await send(tracked?'status':'ping',undefined,tracked?.id);
    if(connection(result)&&result.ok&&result.task)render(result.task);
    else {for(const id of taskButtons)$(id).hidden=true;if(tracked){$('task').hidden=false;$('state').textContent=t(result?.code==='APP_CLOSED'?'closed':result?.code||'error');$('progress-row').hidden=true;$('task-error').textContent=t(result?.code||'error');}}
  }finally{polling=false;}}
  timer=setTimeout(refresh,terminal?5000:2000);
}
async function action(command,url,task_id){
  if(busy)return;busy=true;lastAction={command,url,task_id};buttons(false);$('retry').hidden=true;$('result').textContent=t('connecting');
  try{const result=await send(command,url,task_id);connection(result);feedbackUntil=Date.now()+5000;$('result').textContent=result?.ok?t(['enqueue','retry'].includes(command)?(result.queue_state==='paused'?'queuePaused':'accepted'):command==='cancel'?'cancelRequested':['open','task_open'].includes(command)?'opened':command==='reveal'?(result.focused?'folderOpened':'folderBackground'):'actionDone'):t(result?.code);$('result').className=result?.ok?'':'error';$('retry').hidden=!!result?.ok;}finally{busy=false;buttons(true);await refresh();}
}
$('enqueue').onclick=()=>action('enqueue',current);$('open').onclick=()=>action('open',current);
$('retry').onclick=()=>lastAction&&action(lastAction.command,lastAction.url,lastAction.task_id);
for(const [id,command] of [['reveal','reveal'],['play','play'],['redownload','retry'],['cancel','cancel'],['details','task_open']])$(id).onclick=()=>tracked&&action(command,undefined,tracked.id);
const [tab]=await chrome.tabs.query({active:true,currentWindow:true});current=tab?.url||'';$('title').textContent=tab?.title||'Horizonte Downloader';$('url').textContent=current||t('invalid');buttons(true);if(!validUrl(current))$('result').textContent=t('invalid');
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
window.addEventListener('pagehide',()=>{clearTimeout(timer);life.disconnect();});
await refresh();

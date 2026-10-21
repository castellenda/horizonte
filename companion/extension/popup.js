import {t,validUrl} from './messages.js';
import {describeSource,downloadURL} from './source.js';
document.documentElement.lang=chrome.i18n.getUILanguage();
for(const node of document.querySelectorAll('[data-i18n]'))node.textContent=t(node.dataset.i18n);
for(const node of document.querySelectorAll('[data-label]'))node.setAttribute('aria-label',t(node.dataset.label));
const $=id=>document.getElementById(id);$('url').placeholder=t('urlLabel');const life=chrome.runtime.connect({name:'companion-popup'});
let current='',scope='video',manual=false,activeTab=null,tracked=null,busy=false,polling=false,timer=null,terminal=false,feedbackUntil=0,actionError=false;
const taskButtons=['play','reveal','redownload','cancel'];
function buttons(enabled){
  $('enqueue').disabled=!enabled||!validUrl(current)||!downloadURL(current,scope);
  $('open').disabled=!enabled||!validUrl(current);
  for(const id of taskButtons)$(id).disabled=!enabled;
}
function sourceChanged(){
  const source=describeSource(current);$('scope').hidden=!source.mixed;
  if(scope==='playlist'&&!source.playlist)scope='video';
  $('scope-video').setAttribute('aria-pressed',String(scope==='video'));
  $('scope-playlist').setAttribute('aria-pressed',String(scope==='playlist'));
  $('scope-playlist').disabled=!source.playlist||busy;
  $('source-hint').textContent=source.mix?t('mixLimit'):'';
  buttons(!busy);
}
function connection(result){
  const yes=result?.connected===true;$('connection').textContent=t(yes?'connected':result?.code==='APP_CLOSED'?'closed':'missing');
  $('connection').className=yes?'connected':'';
  $('pending').textContent=yes&&Number.isInteger(result.pending)?t('pending')+result.pending:'';
  return yes;
}
async function send(command,url,task_id){try{return await chrome.runtime.sendMessage({command,...(url?{url}:{}),...(task_id?{task_id}:{})});}catch{return {ok:false,code:'HOST_ERROR'};}}
function render(task){
  if(task.id!==tracked?.id)return;
  $('task').hidden=false;$('task-title').textContent=task.title||t('taskFallback');$('task-title').title=task.title||'';$('task-source').textContent=tracked.source||'';
  $('thumbnail').src=/^data:image\/png;base64,[a-zA-Z0-9+/=]+$/.test(task.thumbnail||'')?task.thumbnail:'logo.svg';
  $('state').textContent=t(task.state);$('state').className=task.state==='failed'?'failed':'';$('task').dataset.state=task.state;
  const metadata=[task.format,task.resolution?task.resolution+'p':'',task.size_bytes?new Intl.NumberFormat(chrome.i18n.getUILanguage(),{maximumFractionDigits:1}).format(task.size_bytes/1048576)+' MB':''];$('metadata').textContent=metadata.filter(Boolean).join(' · ');
  terminal=['completed','failed','cancelled'].includes(task.state);$('progress-row').hidden=terminal||['waiting','pending_analysis'].includes(task.state);
  if(typeof task.percent==='number'&&Number.isFinite(task.percent)){$('progress').value=task.percent;$('percent').textContent=Math.floor(task.percent)+'%';}else{$('progress').removeAttribute('value');$('percent').textContent='';}
  $('task-error').textContent=task.missing?t('FILE_UNAVAILABLE'):task.error?t(task.error):'';
  const allowed=new Set(task.actions||[]);for(const [id,command] of [['play','play'],['reveal','reveal'],['redownload','retry'],['cancel','cancel']])$(id).hidden=!allowed.has(command);
  $('redownload').textContent=t('redownload');
  if(task.state==='completed'&&!actionError&&Date.now()>feedbackUntil)$('result').textContent='';
}
async function syncTab(force=false){
  if(manual&&!force)return;
  try{
    const [tab]=await chrome.tabs.query({active:true,lastFocusedWindow:true});
    if(!tab||!validUrl(tab.url||'')){
      if(!manual&&document.activeElement!==$('url')){current='';activeTab=tab?.id??null;$('url').value='';$('title').textContent=t('currentPage');sourceChanged();}
      return;
    }
    activeTab=tab.id;
    if((force||!manual)&&document.activeElement!==$('url')){
      if(current!==tab.url){current=tab.url;scope='video';$('url').value=current;actionError=false;$('result').textContent='';sourceChanged();}
      $('title').textContent=tab.title||new URL(tab.url).hostname;$('title').title=tab.title||'';
    }
  }catch{/* A tab can disappear while the popup is opening. Manual URL remains usable. */}
}
async function refresh(){
  clearTimeout(timer);
  try{
    if(!document.hidden){
      await syncTab();
      if(!busy&&!polling){polling=true;
        try{
          const stored=await chrome.storage.local.get('lastTask');tracked=stored.lastTask||null;
          const result=await send(tracked?'status':'ping',undefined,tracked?.id);
          if(connection(result)&&result.ok&&result.task)render(result.task);
          else{for(const id of taskButtons)$(id).hidden=true;if(tracked){$('task').hidden=false;$('state').textContent=t(result?.code==='APP_CLOSED'?'closed':result?.code||'error');$('progress-row').hidden=true;$('task-error').textContent=t(result?.code||'error');}}
        }finally{polling=false;}
      }
    }
  }finally{timer=setTimeout(refresh,terminal?4000:1500);}
}
async function action(command,url,task_id){
  if(busy)return;busy=true;buttons(false);$('result').textContent=t('connecting');actionError=false;
  try{
    const result=await send(command,url,task_id);connection(result);feedbackUntil=Date.now()+3500;actionError=!result?.ok;
    $('result').textContent=result?.ok?t(['enqueue','retry'].includes(command)?(result.queue_state==='paused'?'queuePaused':'accepted'):command==='cancel'?'cancelRequested':command==='open'?'opened':command==='reveal'?(result.focused?'folderOpened':'folderBackground'):'actionDone'):t(result?.code);
    $('result').className=result?.ok?'':'error';
  }finally{busy=false;sourceChanged();await refresh();}
}
$('url').addEventListener('input',()=>{
  manual=true;current=$('url').value.trim();scope='video';actionError=false;$('result').textContent='';$('result').className='';
  $('title').textContent=validUrl(current)?new URL(current).hostname:t('manualURL');sourceChanged();
});
$('use-page').onclick=async()=>{manual=false;$('url').blur();await syncTab(true);};
$('scope-video').onclick=()=>{scope='video';sourceChanged();};
$('scope-playlist').onclick=()=>{scope='playlist';sourceChanged();};
$('enqueue').onclick=()=>{const url=downloadURL(current,scope);if(url&&validUrl(current))return action('enqueue',url);};
$('open').onclick=()=>validUrl(current)&&action('open',current);
for(const [id,command] of [['play','play'],['reveal','reveal'],['redownload','retry'],['cancel','cancel']])$(id).onclick=()=>tracked&&action(command,undefined,tracked.id);
chrome.tabs.onActivated.addListener(()=>void syncTab());
chrome.tabs.onUpdated.addListener((id,change)=>{if(id===activeTab&&(change.url||change.title||change.status==='complete'))void syncTab();});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)void refresh();});
window.addEventListener('pagehide',()=>{clearTimeout(timer);life.disconnect();});
sourceChanged();await syncTab();await refresh();

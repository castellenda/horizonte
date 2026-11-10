import {t,validUrl} from './messages.js';
import {describeSource,downloadURL} from './source.js';
import {readActivePage,restoreDraft} from './tab-source.js';
import {initFormatPicker,initResolutionPicker} from './format-picker.js';
document.documentElement.lang=chrome.i18n.getUILanguage();
for(const node of document.querySelectorAll('[data-i18n]'))node.textContent=t(node.dataset.i18n);
for(const node of document.querySelectorAll('[data-label]'))node.setAttribute('aria-label',t(node.dataset.label));
const $=id=>document.getElementById(id);$('url').placeholder=t('urlLabel');const life=chrome.runtime.connect({name:'companion-popup'});
let tabRead=0,sourceEdit=0,restoredPage='';
let current='',pageURL='',scope='video',manual=false,activeTab=null,tracked=null,polling=false,timer=null,terminal=false,feedbackUntil=0,actionError=false;
const taskButtons=['play','reveal','task-open','copy-transcript','transcript-open','transcript-reveal','cancel'];
const busy=new Set(),references={},snapshots={},feedback={download:{},transcription:{}};let selected='download';
const kindFor=command=>command==='transcribe'||command.startsWith('transcript_')?'transcription':'download';
function setFeedback(kind,text,error=false){
  feedback[kind]={text,error};
  if(selected===kind){$('result').textContent=text;$('result').className=error?'error':'';actionError=error;}
}
function buttons(){
  $('enqueue').disabled=busy.has('download')||!validUrl(current)||!downloadURL(current,scope);
  // Navigation remains available even when the current page has no usable URL.
  $('start-transcription').disabled=busy.has('transcription')||!validUrl(current)||!describeSource(current).video||['starting','processing'].includes(snapshots.transcription?.state);
  for(const id of taskButtons)$(id).disabled=busy.has('result');
}
function saveDraft(){
  return chrome.storage.local.set({sourceDraft:{url:current,title:$('title').textContent,manual,scope,limit:Number($('mix-count').value)},downloadFormat:$('file-format').value,downloadResolution:$('download-resolution').value});
}
function sourceChanged(){
  const source=describeSource(current),download=selected==='download';
  $('download-options').hidden=!download;
  $('scope').hidden=!download||!source.collection;
  if(scope==='playlist'&&!source.playlist||scope==='mix'&&!source.mixURL)scope='video';
  if(!source.video&&source.playlist)scope='playlist';
  $('scope-video').disabled=!source.video;
  $('scope-video').className='scope-option'+(scope==='video'?'':' secondary');
  $('scope-playlist').className='scope-option'+(scope==='video'?' secondary':'');
  $('scope-video').textContent=t('currentVideo');
  $('scope-video').setAttribute('aria-pressed',String(scope==='video'));
  $('scope-playlist').textContent=t(source.mixURL?'mix':'wholePlaylist');
  $('scope-playlist').setAttribute('aria-pressed',String(scope!=='video'));
  $('scope-playlist').disabled=!(source.playlist||source.mixURL)||busy.has('download');
  $('mix-count-row').hidden=!download||scope!=='mix';
  $('source-hint').hidden=!download||scope!=='mix';$('source-hint').textContent='ⓘ '+t('mixLimitShort');$('source-details').textContent=t('mixMaximum');$('source-details').hidden=true;document.body.dataset.compact=download&&['mix','playlist'].includes(scope)?scope:'';
  $('mix-count-row').querySelector('span').textContent=t('mixCountShort');$('mix-count').setAttribute('aria-label',t('mixCount'));
  $('enqueue').textContent=scope==='mix'?t('startMix').replace('{count}',$('mix-count').value):scope==='playlist'?t('startPlaylist'):t('startDownload');
  buttons();
}
function connection(result){
  const yes=result?.connected===true;$('connection').textContent=t(yes?'connected':result?.code==='APP_CLOSED'?'closed':'missing');
  $('connection').className=yes?'connected':'';
  $('pending').textContent=yes&&Number.isInteger(result.pending)?t('pending')+result.pending:'';
  return yes;
}
async function send(command,url,task_id,options={}){try{return await chrome.runtime.sendMessage({command,...(url?{url}:{}),...(task_id?{task_id}:{}),...options});}catch{return {ok:false,code:'HOST_ERROR'};}}
// v1.0.3 (option A): the same single line as the app, driven only by the task state/percent sent by
// Horizonte. Real percent -> the line fills; working without a number -> a green light glides on it;
// a completion this popup actually watched -> the full line flashes once; failed -> red line (CSS).
const watched={};
function animate(task){
  const card=$('task'),state=task.state,known=typeof task.percent==='number'&&Number.isFinite(task.percent);
  let mode='';
  const working=['analyzing','starting','pending_analysis','processing','downloading','finishing'].includes(state);
  if(working&&known){mode='fill';card.style.setProperty('--fill',String(Math.max(0,Math.min(100,task.percent))/100));}
  else if(task.filled&&state==='finishing'){mode='fill';card.style.setProperty('--fill','1');}
  else if(working){mode='strip';card.style.setProperty('--fill',state==='processing'&&task.stage==='diarization'?'1':'0');}
  else card.style.removeProperty('--fill');
  card.dataset.anim=mode;
  const before=watched[task.id];watched[task.id]=state;
  if(state==='completed'&&before&&!['completed','failed','cancelled','interrupted'].includes(before)){
    card.classList.remove('sweep');void card.offsetWidth;card.classList.add('sweep');card.dataset.sweepId=task.id;
  }else if(state!=='completed'||card.dataset.sweepId!==task.id)card.classList.remove('sweep');
}
function render(task){
  if(task.id!==tracked?.id)return;
  $('task').hidden=false;$('task-title').textContent=task.title||t(selected==='transcription'?'transcriptionFallback':'taskFallback');$('task-title').title=task.title||'';$('task-source').textContent=tracked.source||'';
  $('thumbnail').src=/^data:image\/png;base64,[a-zA-Z0-9+/=]+$/.test(task.thumbnail||'')?task.thumbnail:'logo.svg';
  const transcription=selected==='transcription';
  $('task-heading').textContent=t(transcription?'transcriptionActivity':'lastTask');
  $('state').textContent=t(transcription?(task.state==='completed'?'transcriptionCompleted':task.state==='processing'?task.stage||'transcription':task.state):task.state);$('state').className=task.state==='failed'?'failed':'';$('task').dataset.state=task.state;$('task').dataset.kind=transcription?'transcription':'download';
  const metadata=[task.format,task.resolution?task.resolution+'p':'',task.size_bytes?new Intl.NumberFormat(chrome.i18n.getUILanguage(),{maximumFractionDigits:1}).format(task.size_bytes/1048576)+' MB':''];$('metadata').textContent=metadata.filter(Boolean).join(' · ');
  terminal=['completed','failed','cancelled','interrupted'].includes(task.state);$('progress-row').hidden=terminal||['waiting','pending_analysis'].includes(task.state);
  if(typeof task.percent==='number'&&Number.isFinite(task.percent)){$('progress').value=task.percent;$('percent').textContent=Math.floor(task.percent)+'%';}else if(task.filled){$('progress').value=100;$('percent').textContent='';}else{$('progress').removeAttribute('value');$('percent').textContent='';}
  $('task-error').textContent=task.missing?t('FILE_UNAVAILABLE'):task.error?t(task.error):'';
  animate(task);
  const allowed=new Set(task.actions||[]);for(const id of taskButtons)$(id).hidden=true;
  const actions=transcription?[['copy-transcript','transcript_text'],['transcript-open','transcript_open'],['transcript-reveal','transcript_reveal']]:[['play','play'],['reveal','reveal'],['task-open','task_open'],['cancel','cancel']];
  for(const [id,command] of actions)$(id).hidden=!allowed.has(command)||(id==='task-open'&&!terminal);
  buttons();
  if([t('accepted'),t('transcriptionAccepted')].includes(feedback[selected].text))setFeedback(selected,'');
  if(task.state==='completed'&&!actionError&&Date.now()>feedbackUntil)setFeedback(selected,'');
}
async function syncTab(force=false){
  const read=++tabRead,edit=sourceEdit;
  const tab=await readActivePage(chrome);
  if(read!==tabRead||edit!==sourceEdit)return false;
  activeTab=tab?.id??null;pageURL=validUrl(tab?.url||'')?tab.url:'';
  // The heading describes the browser, never a saved manual draft or last task.
  $('title').textContent=pageURL?(tab.title||new URL(pageURL).hostname):t('currentPage');
  $('title').title=$('title').textContent;
  if(manual&&!force)return true;
  if(!force&&document.activeElement===$('url'))return true;
  // Missing/restricted metadata must not leave an old automatic URL sendable.
  if(current!==pageURL){current=pageURL;scope=pageURL&&pageURL===restoredPage?scope:'video';$('url').value=current;setFeedback(selected,'');}
  restoredPage='';
  sourceChanged();await saveDraft();return true;
}
function showActivity(){
  tracked=references[selected]||null;
  const transcription=selected==='transcription';
  $('tab-download').className=transcription?'secondary':'';
  $('transcribe').className=transcription?'':'secondary';
  $('tab-download').setAttribute('aria-pressed',String(!transcription));
  $('transcribe').setAttribute('aria-pressed',String(transcription));
  $('enqueue').hidden=transcription;
  $('transcription-options').hidden=!transcription;
  $('pending').hidden=transcription;
  $('result').textContent=feedback[selected].text||'';
  $('result').className=feedback[selected].error?'error':'';
  actionError=!!feedback[selected].error;
  sourceChanged();
  $('task').hidden=!tracked;$('task').setAttribute('aria-label',t(selected==='transcription'?'transcriptionActivity':'downloadActivity'));
  for(const id of taskButtons)$(id).hidden=true;
  if(tracked&&snapshots[selected])render(snapshots[selected]);
  buttons();
}
async function refresh(){
  clearTimeout(timer);
  try{
    if(!document.hidden){
      await syncTab();
      if(!polling){polling=true;
        try{
          const stored=await chrome.storage.local.get(['lastTask','lastTranscription','selectedActivity']);
          references.download=stored.lastTask||null;references.transcription=stored.lastTranscription||null;
          selected=stored.selectedActivity||selected;
          // Keep the selected screen even when its task reference is empty.
          const kinds=['download','transcription'].filter(kind=>references[kind]);
          const results=await Promise.all(kinds.map(kind=>send(kind==='download'?'status':'transcript_status',undefined,references[kind].id)));
          if(!results.length)connection(await send('ping'));
          for(let i=0;i<kinds.length;i++){
            const kind=kinds[i],result=results[i];connection(result);
            if(result.ok&&result.task?.id===references[kind].id)snapshots[kind]=result.task;
            else delete snapshots[kind];
          }
          showActivity();
          if(tracked&&!snapshots[selected]){
            const result=results[kinds.indexOf(selected)];$('task').dataset.anim='';$('task').classList.remove('sweep');$('task').style.removeProperty('--fill');$('state').textContent=t(result?.code||'error');$('progress-row').hidden=true;$('task-error').textContent='';$('task-title').textContent=t(selected==='transcription'?'transcriptionFallback':'taskFallback');$('task-heading').textContent=t(selected==='transcription'?'transcriptionActivity':'lastTask');$('metadata').textContent='';$('task-source').textContent=tracked.source||'';$('thumbnail').src='logo.svg';$('task').dataset.state='interrupted';
            // Explicit result actions can restart a closed app; status never does.
            if(result?.code==='APP_CLOSED')for(const id of selected==='transcription'?['copy-transcript','transcript-open','transcript-reveal']:['task-open'])$(id).hidden=false;
          }
        }finally{polling=false;}
      }
    }
  }finally{timer=setTimeout(refresh,terminal?4000:1500);}
}
async function action(command,url,task_id,options={}){
  const activity=['enqueue','transcribe'].includes(command)?kindFor(command):selected;
  const key=['enqueue','transcribe'].includes(command)?activity:'result';
  if(busy.has(key))return;
  busy.add(key);buttons();setFeedback(activity,t('connecting'));
  try{
    const result=await send(command,url,task_id,options);connection(result);feedbackUntil=Date.now()+3500;
    const message=result?.ok?t(command==='transcribe'?'transcriptionAccepted':command==='enqueue'?(result.queue_state==='paused'?'queuePaused':'accepted'):command==='cancel'?'cancelRequested':command==='reveal'||command==='transcript_reveal'?(result.focused?'folderOpened':'folderBackground'):'actionDone'):t(result?.code);
    // Late replies belong to their originating screen and never change navigation.
    setFeedback(activity,message,!result?.ok);
  }finally{busy.delete(key);sourceChanged();await refresh();}
}
async function copyTranscript(){
  if(!tracked||selected!=='transcription'||busy.has('result'))return;
  const id=tracked.id;busy.add('result');buttons();setFeedback('transcription',t('copying'));
  try{
    let cursor=0,token,hash,total,text='';
    do{
      const result=await send('transcript_text',undefined,id,{cursor,...(token?{copy_token:token}:{})});
      if(!result.ok)throw Error(result.code);
      if(typeof result.text!=='string'||!Number.isSafeInteger(result.total)||result.total<0||!Number.isSafeInteger(cursor))throw Error('COPY_FAILED');
      if(token&&(result.copy_token!==token||result.sha256!==hash||result.total!==total))throw Error('COPY_FAILED');
      token=result.copy_token;hash=result.sha256;total=result.total;
      const end=cursor+Array.from(result.text).length;
      if(end>total||(result.next_cursor!==null&&result.next_cursor!==end)||end<=cursor||(result.next_cursor===null&&end!==total))throw Error('COPY_FAILED');
      text+=result.text;cursor=result.next_cursor;
    }while(cursor!==null);
    const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text));
    if([...new Uint8Array(digest)].map(x=>x.toString(16).padStart(2,'0')).join('')!==hash)throw Error('COPY_FAILED');
    await navigator.clipboard.writeText(text);
    setFeedback('transcription',t('copied'));
  }catch(error){setFeedback('transcription',t(['COPY_EXPIRED','RESULT_NOT_FOUND','RESULT_NOT_READY'].includes(error.message)?error.message:'COPY_FAILED'),true);}
  finally{feedbackUntil=Date.now()+3500;busy.delete('result');buttons();}
}
$('url').addEventListener('input',()=>{
  sourceEdit++;manual=true;current=$('url').value.trim();scope='video';actionError=false;$('result').textContent='';$('result').className='';
  sourceChanged();void saveDraft();
});
$('use-page').onclick=async()=>{sourceEdit++;manual=false;$('url').blur();await syncTab(true);};
$('scope-video').onclick=()=>{scope='video';sourceChanged();void saveDraft();};
$('scope-playlist').onclick=()=>{scope=describeSource(current).mixURL?'mix':'playlist';sourceChanged();void saveDraft();};
$('enqueue').onclick=async()=>{if(!await syncTab())return;const url=downloadURL(current,scope);if(url&&validUrl(current))return action('enqueue',url,undefined,{format:$('file-format').value,height:['mp3','m4a'].includes($('file-format').value)?null:Number($('download-resolution').value)||null,download_type:scope,...(scope==='mix'?{mix_limit:Number($('mix-count').value)}:{})});};
$('file-format').onchange=()=>{resolutionPicker.setDisabled(['mp3','m4a'].includes($('file-format').value));void saveDraft();};
$('download-resolution').onchange=()=>void saveDraft();
$('mix-count').onchange=()=>{sourceChanged();void saveDraft();};
async function selectScreen(kind){selected=kind;showActivity();await chrome.storage.local.set({selectedActivity:kind});}
$('tab-download').onclick=()=>selectScreen('download');
$('transcribe').onclick=()=>selectScreen('transcription');
// r6: timestamps are always kept by Horizonte; the extension chooses only the speaker count.
const speakersCount=()=>{$('speakers-count').disabled=!$('speakers').checked;};
$('speakers').addEventListener('change',()=>{speakersCount();chrome.storage.local.set({transcriptionOptions:{speakers:$('speakers').checked,count:Number($('speakers-count').value)}});});
$('speakers-count').addEventListener('change',()=>chrome.storage.local.set({transcriptionOptions:{speakers:$('speakers').checked,count:Number($('speakers-count').value)}}));
chrome.storage.local.get('transcriptionOptions').then(({transcriptionOptions:o})=>{if(o){$('speakers').checked=!!o.speakers;if([0,1,2,3,4].includes(o.count))$('speakers-count').value=String(o.count);}speakersCount();});
$('start-transcription').onclick=async()=>{if(!await syncTab())return;const url=describeSource(current).video;if(url&&validUrl(current))return action('transcribe',url,undefined,{speakers:$('speakers').checked,timecodes:false,...($('speakers').checked?{speakers_expected:Number($('speakers-count').value)}:{})});};
for(const [id,command] of [['play','play'],['reveal','reveal'],['task-open','task_open'],['cancel','cancel'],['transcript-open','transcript_open'],['transcript-reveal','transcript_reveal']])$(id).onclick=()=>tracked&&action(command,undefined,tracked.id);
$('copy-transcript').onclick=copyTranscript;

chrome.tabs.onActivated.addListener(()=>void syncTab());
chrome.windows.onFocusChanged.addListener(()=>void syncTab());
chrome.tabs.onUpdated.addListener((id,change)=>{if(id===activeTab&&(change.url||change.title||change.status==='complete'))void syncTab();});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)void refresh();});
window.addEventListener('pagehide',()=>{clearTimeout(timer);life.disconnect();});
const saved=await chrome.storage.local.get(['sourceDraft','downloadFormat','downloadResolution']);
if(['mp4','mkv','mp3','m4a'].includes(saved.downloadFormat))$('file-format').value=saved.downloadFormat;
if(['','2160','1440','1080','720','480','360'].includes(saved.downloadResolution))$('download-resolution').value=saved.downloadResolution;
const draft=restoreDraft(saved.sourceDraft);restoredPage=!draft.manual&&typeof saved.sourceDraft?.url==='string'?saved.sourceDraft.url:'';current=draft.url;manual=draft.manual;scope=draft.scope;$('url').value=current;$('title').textContent=t('currentPage');if(draft.limit)$('mix-count').value=String(draft.limit);
for(const option of $('file-format').options)option.textContent=option.value.toUpperCase()+' — '+t(['mp3','m4a'].includes(option.value)?'audioKind':'videoKind');
for(const option of $('mix-count').options)option.textContent=t('itemCount').replace('{count}',option.value);
for(const option of $('download-resolution').options)option.textContent=option.value?option.value+'p':t('bestResolution');
initFormatPicker();
const resolutionPicker=initResolutionPicker();resolutionPicker.setDisabled(['mp3','m4a'].includes($('file-format').value));
$('source-hint').onclick=()=>{$('source-details').hidden=!$('source-details').hidden;};
document.addEventListener('keydown',e=>{if(e.key==='Escape')$('source-details').hidden=true;});
showActivity();await syncTab();await refresh();

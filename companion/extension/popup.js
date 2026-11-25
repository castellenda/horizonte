import {t,validUrl} from './messages.js';
import {describeSource,downloadURL} from './source.js';
import {readActivePage,restoreDraft} from './tab-source.js';
import {initFormatPicker,initResolutionPicker,setBestResolution} from './format-picker.js';
// v1.0.4: the popup follows the app's look (dark / light / the hidden pink); last known look first,
// so it never flashes the wrong colours while Horizonte answers.
const THEMES=['dark','light','pink'];
{const {theme}=await chrome.storage.local.get('theme');if(THEMES.includes(theme))document.documentElement.dataset.theme=theme;}
document.documentElement.lang=chrome.i18n.getUILanguage();
for(const node of document.querySelectorAll('[data-i18n]'))node.textContent=t(node.dataset.i18n);
for(const node of document.querySelectorAll('[data-label]'))node.setAttribute('aria-label',t(node.dataset.label));
const $=id=>document.getElementById(id);$('url').placeholder=t('urlLabel');const life=chrome.runtime.connect({name:'companion-popup'});
let tabRead=0,sourceEdit=0,restoredPage='',resolutionPicker=null;
let current='',pageURL='',scope='video',manual=false,activeTab=null,tracked=null,polling=false,timer=null,terminal=false,feedbackUntil=0,actionError=false;
const taskButtons=['play','reveal','task-open','copy-transcript','transcript-open','transcript-reveal','cancel'];
const busy=new Set(),references={},snapshots={},feedback={download:{},transcription:{},images:{}};let selected='download';
const kindFor=command=>command==='transcribe'||command.startsWith('transcript_')?'transcription':'download';
function setFeedback(kind,text,error=false){
  feedback[kind]={text,error};
  if(selected===kind){$('result').textContent=text;$('result').className=error?'error':'';actionError=error;}
}
function buttons(){
  $('enqueue').disabled=busy.has('download')||!validUrl(current)||!downloadURL(current,scope)||(clipMode==='part'&&!clipReady());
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
  renderClip();renderImages();
  buttons();
}
function connection(result){
  const yes=result?.connected===true;$('connection').textContent=t(yes?'connected':result?.code==='APP_CLOSED'?'closed':'missing');
  $('connection').className=yes?'connected':'';
  if(yes&&THEMES.includes(result.theme))applyTheme(result.theme,true);
  if(yes&&Array.isArray(result.capabilities))appImages=result.capabilities.includes('images');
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
  animate(task);progressButton(task);
  const allowed=new Set(task.actions||[]);for(const id of taskButtons)$(id).hidden=true;
  const actions=transcription?[['copy-transcript','transcript_text'],['transcript-open','transcript_open'],['transcript-reveal','transcript_reveal']]:[['play','play'],['reveal','reveal'],['task-open','task_open'],['cancel','cancel']];
  for(const [id,command] of actions)$(id).hidden=!allowed.has(command)||(id==='task-open'&&!terminal);
  buttons();
  if([t('accepted'),t('transcriptionAccepted')].includes(feedback[selected].text))setFeedback(selected,'');
  if(task.state==='completed'&&!actionError&&Date.now()>feedbackUntil)setFeedback(selected,'');
}
// v1.0.6 (Companion v2): while the download sent from this page runs, the Baixar button itself is the
// progress (a fill from the real percent, the state as its text); it goes back to "Baixar" at the end.
function progressButton(task){
  const button=$('enqueue'),working=selected==='download'&&['analyzing','starting','pending_analysis','processing','downloading','finishing','waiting'].includes(task.state)&&!!tracked?.url&&tracked.url===current;
  button.classList.toggle('running',working);
  if(working){const known=typeof task.percent==='number'&&Number.isFinite(task.percent);
    button.style.setProperty('--fill',String(known?Math.max(0,Math.min(100,task.percent))/100:0));
    button.dataset.label=t(task.state)+(known?' · '+Math.floor(task.percent)+'%':'');button.textContent=button.dataset.label;button.disabled=true;}
  else if(button.dataset.label){delete button.dataset.label;button.style.removeProperty('--fill');sourceChanged();}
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
  if(current!==pageURL){current=pageURL;scope=pageURL&&pageURL===restoredPage?scope:'video';$('url').value=current;setFeedback(selected,'');resetClip();void readBestResolution();}
  restoredPage='';
  sourceChanged();await saveDraft();return true;
}
function showActivity(){
  tracked=references[selected]||null;
  const transcription=selected==='transcription';
  // v1.0.6: three sections (Baixar · Imagens · Transcrever) with a sliding pill, like the app's top bar
  for(const [id,kind] of [['tab-download','download'],['tab-images','images'],['transcribe','transcription']]){
    $(id).className=selected===kind?'':'secondary';$(id).setAttribute('aria-pressed',String(selected===kind));}
  document.querySelector('.main-actions').dataset.selected=selected;
  $('enqueue').hidden=selected!=='download';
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
// ---- v1.0.4: theme switch on the logo (click: light/dark; hold 3 s: pink), synced with the app ----
function systemTheme(){return matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}
function applyTheme(mode,animate=false){
  if(!THEMES.includes(mode)||document.documentElement.dataset.theme===mode)return;
  const go=()=>{document.documentElement.dataset.theme=mode;};
  const r=$('brand').getBoundingClientRect();
  document.documentElement.style.setProperty('--reveal-x',Math.round(r.left+r.width/2)+'px');
  document.documentElement.style.setProperty('--reveal-y',Math.round(r.top+r.height/2)+'px');
  if(animate&&document.startViewTransition&&!matchMedia('(prefers-reduced-motion: reduce)').matches)document.startViewTransition(go);else go();
  void chrome.storage.local.set({theme:mode});
}
let holdTimer=null,held=false;
function themeChosen(mode){applyTheme(mode,true);void send('set_theme',undefined,undefined,{theme:mode});}
$('brand').addEventListener('pointerdown',e=>{if(e.button!==0)return;held=false;$('brand').classList.add('holding');holdTimer=setTimeout(()=>{held=true;holdTimer=null;$('brand').classList.remove('holding');themeChosen('pink');},3000);});
const cancelHold=()=>{clearTimeout(holdTimer);holdTimer=null;$('brand').classList.remove('holding');};
$('brand').addEventListener('pointerleave',cancelHold);$('brand').addEventListener('pointercancel',cancelHold);
$('brand').addEventListener('click',()=>{cancelHold();if(held){held=false;return;}const now=document.documentElement.dataset.theme||systemTheme();themeChosen(now==='light'?'dark':now==='dark'?'light':'dark');});
$('brand').title=t('themeToggle');

// ---- v1.0.4: format first, then resolution (hidden for audio); "best" names the video's top resolution ----
function audioFormat(){const audio=['mp3','m4a'].includes($('file-format').value);resolutionPicker?.setDisabled(audio);$('resolution-trigger').parentElement.hidden=audio;}
const QUALITY={highres:4320,hd2160:2160,hd1440:1440,hd1080:1080,hd720:720,large:480,medium:360,small:240,tiny:144};
async function readBestResolution(){
  let top=null;
  if(activeTab!=null&&pageURL&&youtube(pageURL)){
    try{const [r]=await chrome.scripting.executeScript({target:{tabId:activeTab},world:'MAIN',func:()=>{const p=document.getElementById('movie_player');try{return p&&p.getAvailableQualityLevels?p.getAvailableQualityLevels():[];}catch{return [];}}});
      const heights=(r?.result||[]).map(q=>QUALITY[q]).filter(Boolean);if(heights.length)top=Math.min(2160,Math.max(...heights));}catch{}
  }
  setBestResolution(top);resolutionPicker?.refresh();
}

// ---- v1.0.4: download a clip straight from the Companion ----
let clipMode='full',clip={start:null,end:null,duration:null,now:null},clipSpace=0;
const youtube=url=>{try{return ['www.youtube.com','youtube.com','m.youtube.com','music.youtube.com','youtu.be'].includes(new URL(url).hostname);}catch{return false;}};
function clock(sec){sec=Math.max(0,Math.floor(sec));const h=Math.floor(sec/3600),m=Math.floor(sec/60)%60,s=sec%60;return h?`${h}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`:`${m}:${String(s).padStart(2,'0')}`;}
function parseClock(text){const m=String(text).trim().match(/^(?:(\d+):)?(\d{1,2}):(\d{2})$/);if(!m||+m[3]>59||m[1]!==undefined&&+m[2]>59)return null;return (+(m[1]||0))*3600+(+m[2])*60+(+m[3]);}
function clipReady(){return clip.start!=null&&clip.end!=null&&clip.end>clip.start&&(!clip.duration||clip.end<=clip.duration);}
function resetClip(){clip={start:null,end:null,duration:null,now:null};$('clip-start').value='';$('clip-end').value='';}
function measureClip(){const box=$('clip-box'),was=box.hidden;box.hidden=false;const style=getComputedStyle(box);clipSpace=box.offsetHeight+parseFloat(style.marginTop)+parseFloat(style.marginBottom);box.hidden=was;renderClip();}
function renderClip(){
  const download=selected==='download',allowed=scope==='video'&&youtube(current)&&!!describeSource(current).video;
  if(!allowed&&clipMode==='part')clipMode='full';
  $('clip-part').disabled=!allowed;$('clip-part').title=allowed?'':t('clipYouTubeOnly');
  $('clip-full').setAttribute('aria-checked',String(clipMode==='full'));$('clip-part').setAttribute('aria-checked',String(clipMode==='part'));
  const part=clipMode==='part'&&download;$('clip-box').hidden=!part;
  // Same popup height with Completo or Trecho: the clip's room stays below the button.
  $('clip-space').style.height=(download&&!part&&clipSpace?clipSpace:0)+'px';
  for(const [key,id] of [['start','clip-start'],['end','clip-end']])if(document.activeElement!==$(id))$(id).value=clip[key]==null?'':clock(clip[key]);
  $('clip-start-now').setAttribute('aria-pressed',String(clip.start!=null));$('clip-end-now').setAttribute('aria-pressed',String(clip.end!=null));
  const invalid=clip.start!=null&&clip.end!=null&&!clipReady();
  $('clip-note').textContent=invalid?t('clipNoteInvalid'):clipReady()?t('clipNoteDone').replace('{length}',clock(clip.end-clip.start)).replace('{start}',clock(clip.start)).replace('{end}',clock(clip.end)):clip.start!=null?t('clipNoteEnd'):t('clipNoteStart');
  $('clip-note').className=invalid?'error':'';
  const total=clip.duration||Math.max(clip.end||0,clip.now||0,1),pct=v=>Math.max(0,Math.min(100,v/total*100))+'%';
  const fill=$('clip-fill');fill.className=clipReady()?'done':'';
  fill.style.left=clip.start!=null?pct(clip.start):'0%';
  fill.style.width=clip.start==null?'0%':clipReady()?`calc(${pct(clip.end)} - ${pct(clip.start)})`:`calc(${pct(Math.max(clip.start,clip.now||clip.start))} - ${pct(clip.start)})`;
  $('clip-head').hidden=clip.now==null;$('clip-head').style.left=pct(clip.now||0);
  if(part&&scope==='video')$('enqueue').textContent=t('startClip');
}
async function pageTime(){
  if(activeTab==null||!pageURL||current!==pageURL)return null;
  try{const [r]=await chrome.scripting.executeScript({target:{tabId:activeTab},world:'MAIN',func:()=>{const all=[...document.querySelectorAll('video')];const v=all.find(x=>x.duration>0&&!x.paused)||all.find(x=>x.duration>0)||all[0];return v?{time:v.currentTime,duration:Number.isFinite(v.duration)?v.duration:null}:null;}});return r?.result||null;}catch{return null;}
}
async function markNow(which){
  const r=await pageTime();
  if(!r){$('clip-note').textContent=t('clipNoVideo');$('clip-note').className='error';return;}
  clip.now=r.time;if(r.duration)clip.duration=Math.floor(r.duration);
  if(which==='start'){clip.start=Math.floor(r.time);if(clip.end!=null&&clip.end<=clip.start)clip.end=null;}
  else clip.end=Math.min(Math.ceil(r.time),clip.duration||Infinity);
  renderClip();buttons();
}
async function clipFields(){
  if(clipMode!=='part'||scope!=='video'||!clipReady())return {};
  if(!clip.duration){const r=await pageTime();if(r?.duration)clip.duration=Math.floor(r.duration);}
  return {clip_start:clip.start,clip_end:clip.end,clip_duration:Math.max(clip.duration||0,clip.end)};
}
$('clip-full').onclick=()=>{clipMode='full';renderClip();buttons();};
$('clip-part').onclick=()=>{if($('clip-part').disabled)return;clipMode='part';renderClip();buttons();};
$('clip-start-now').onclick=()=>markNow('start');$('clip-end-now').onclick=()=>markNow('end');
for(const [key,id] of [['start','clip-start'],['end','clip-end']])$(id).addEventListener('change',()=>{const v=parseClock($(id).value);clip[key]=v;if(v!=null&&clip.duration&&v>clip.duration)clip[key]=clip.duration;renderClip();buttons();});

$('url').addEventListener('input',()=>{
  sourceEdit++;manual=true;current=$('url').value.trim();scope='video';actionError=false;$('result').textContent='';$('result').className='';resetClip();
  sourceChanged();void saveDraft();
});
$('use-page').onclick=async()=>{sourceEdit++;manual=false;$('url').blur();await syncTab(true);};
$('scope-video').onclick=()=>{scope='video';sourceChanged();void saveDraft();};
$('scope-playlist').onclick=()=>{scope=describeSource(current).mixURL?'mix':'playlist';sourceChanged();void saveDraft();};
$('enqueue').onclick=async()=>{if(!await syncTab())return;const url=downloadURL(current,scope);if(url&&validUrl(current))return action('enqueue',url,undefined,{format:$('file-format').value,height:['mp3','m4a'].includes($('file-format').value)?null:Number($('download-resolution').value)||null,download_type:scope,...(scope==='mix'?{mix_limit:Number($('mix-count').value)}:{}),...(await clipFields())});};
$('file-format').onchange=()=>{audioFormat();void saveDraft();};
$('download-resolution').onchange=()=>void saveDraft();
$('mix-count').onchange=()=>{sourceChanged();void saveDraft();};
async function selectScreen(kind){selected=kind;showActivity();await chrome.storage.local.set({selectedActivity:kind});}
$('tab-download').onclick=()=>selectScreen('download');
$('transcribe').onclick=()=>selectScreen('transcription');
$('tab-images').onclick=()=>selectScreen('images');
// r6: timestamps are always kept by Horizonte; the extension chooses only the speaker count.
const speakersCount=()=>{$('speakers-count').disabled=!$('speakers').checked;};
$('speakers').addEventListener('change',()=>{speakersCount();chrome.storage.local.set({transcriptionOptions:{speakers:$('speakers').checked,count:Number($('speakers-count').value)}});});
$('speakers-count').addEventListener('change',()=>chrome.storage.local.set({transcriptionOptions:{speakers:$('speakers').checked,count:Number($('speakers-count').value)}}));
chrome.storage.local.get('transcriptionOptions').then(({transcriptionOptions:o})=>{if(o){$('speakers').checked=!!o.speakers;if([0,1,2,3,4].includes(o.count))$('speakers-count').value=String(o.count);}speakersCount();});
$('start-transcription').onclick=async()=>{if(!await syncTab())return;const url=describeSource(current).video;if(url&&validUrl(current))return action('transcribe',url,undefined,{speakers:$('speakers').checked,timecodes:false,...($('speakers').checked?{speakers_expected:Number($('speakers-count').value)}:{})});};
for(const [id,command] of [['play','play'],['reveal','reveal'],['task-open','task_open'],['cancel','cancel'],['transcript-open','transcript_open'],['transcript-reveal','transcript_reveal']])$(id).onclick=()=>tracked&&action(command,undefined,tracked.id);
$('copy-transcript').onclick=copyTranscript;

// ---- v1.0.5: "Baixar imagens" — photos and videos of the Instagram post open in this tab ----
// The post is read here, in the user's own logged-in browser; only the media addresses go to Horizonte,
// which saves photos in "Imagens" and videos in the downloads folder. No password or cookie leaves the browser.
let appImages=true,imagesBatch=null,postItems=null,postAuthor='',postRead='';
const instagramCode=url=>{try{const u=new URL(url);if(!['www.instagram.com','instagram.com'].includes(u.hostname))return null;const m=u.pathname.match(/^\/(?:[A-Za-z0-9._]+\/)?p\/([A-Za-z0-9_-]{5,64})\/?/);return m?m[1]:null;}catch{return null;}};
function imagesNote(text,error=false,reveal=false){$('images-note').textContent=text;$('images-note').className=error?'error':'';$('images-reveal').hidden=!reveal;}
function renderImages(){
  const code=instagramCode(current),show=selected==='images';
  $('images-box').hidden=!show;
  if(!show)return;
  // v1.0.6: the Imagens section; outside an Instagram post it says where the photos come from
  $('images-actions').hidden=!code;$('images-count').hidden=!code;
  if(!code){imagesNote(t('imagesHere'));return;}
  if($('images-note').textContent===t('imagesHere'))imagesNote('');
  if(code!==postRead&&current===pageURL&&activeTab!=null){postRead=code;postItems=null;void readPost(code);}
  const photos=(postItems||[]).filter(i=>!i.video).length,videos=(postItems||[]).length-photos,working=busy.has('images')||!appImages;
  $('images-count').textContent=postItems?[photos?t(photos===1?'onePhoto':'manyPhotos').replace('{n}',photos):'',videos?t(videos===1?'oneVideo':'manyVideos').replace('{n}',videos):''].filter(Boolean).join(' · '):'';
  $('save-all').hidden=!postItems||!(photos&&videos);$('save-all').textContent=t('saveAll').replace('{n}',photos+videos);
  $('save-photos').hidden=!postItems||!photos;$('save-photos').textContent=photos&&videos?t('savePhotosOnly'):t(photos===1?'saveOnePhoto':'savePhotos').replace('{n}',photos);
  $('save-videos').hidden=!postItems||!videos;$('save-videos').textContent=photos&&videos?t('saveVideosOnly'):t(videos===1?'saveOneVideo':'saveVideos').replace('{n}',videos);
  for(const id of ['save-all','save-photos','save-videos'])$(id).disabled=working;
  if(!appImages)imagesNote(t('imagesUpdateApp'),true);
}
function collectPostMedia(code){
  // Runs in the page (MAIN world) with the user's own session.
  const best=img=>{let url=img.currentSrc||img.src,width=img.naturalWidth||0;for(const part of (img.srcset||'').split(',')){const [u,w]=part.trim().split(/\s+/);const n=parseInt(w,10);if(u&&n>width){url=u;width=n;}}return url;};
  const allowed=u=>{try{const h=new URL(u).hostname;return h.endsWith('.cdninstagram.com')||h.endsWith('.fbcdn.net');}catch{return false;}};
  const top=list=>[...(list||[])].sort((a,b)=>b.width*b.height-a.width*a.height)[0]?.url;
  return (async()=>{
    const out={author:'',items:[]};
    try{
      const alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';let id=0n;
      for(const c of code.slice(0,11))id=id*64n+BigInt(alphabet.indexOf(c));
      const r=await fetch('/api/v1/media/'+id+'/info/',{credentials:'include',headers:{'X-IG-App-ID':'936619743392459'}});
      if(r.ok){const j=await r.json();const item=j?.items?.[0];out.author=item?.user?.username||'';
        for(const n of (item?.carousel_media||(item?[item]:[]))){
          const video=n.media_type===2||n.video_versions?top(n.video_versions):null,photo=top(n.image_versions2?.candidates);
          if(video&&allowed(video))out.items.push({url:video,video:true});else if(!video&&photo&&allowed(photo))out.items.push({url:photo,video:false});
        }}
    }catch{}
    if(!out.items.length){
      const root=document.querySelector('main article')||document.querySelector('article')||document.querySelector('main')||document;
      for(const img of root.querySelectorAll('img')){
        const url=best(img);if(!allowed(url)||(img.naturalWidth&&img.naturalWidth<300)||/profile|perfil/i.test(img.alt||''))continue;
        if(!out.items.some(i=>i.url===url))out.items.push({url,video:false});
      }
      if(!out.author){const a=document.querySelector('header a[href^="/"][role="link"]')||document.querySelector('article header a[href^="/"]');const m=a?.getAttribute('href')?.match(/^\/([A-Za-z0-9._]{1,64})\/?$/);if(m)out.author=m[1];}
    }
    out.items=out.items.slice(0,20);return out;
  })();
}
async function readPost(code){
  imagesNote(t('imagesReading'));
  let found=null;
  try{const [r]=await chrome.scripting.executeScript({target:{tabId:activeTab},world:'MAIN',func:collectPostMedia,args:[code]});found=r?.result||null;}catch{}
  if(postRead!==code)return;
  postItems=found?.items||[];postAuthor=/^[A-Za-z0-9._]{1,64}$/.test(found?.author||'')?found.author:'';
  imagesNote(postItems.length?'':t('imagesNone'),!postItems.length);renderImages();
}
async function followImages(batch){
  for(let i=0;i<1200&&imagesBatch===batch;i++){
    await new Promise(r=>setTimeout(r,500));
    const result=await send('images_status',undefined,batch);
    if(!result.ok){imagesNote(t(result.code),true);return;}
    if(result.done){
      if(result.saved)imagesNote((result.saved===1?t('mediaSavedOne'):t('mediaSaved').replace('{n}',result.saved))+(result.failed?' '+t('imagesFailed').replace('{n}',result.failed):''),false,true);
      else imagesNote(t('imagesNoneSaved'),true);
      return;
    }
    imagesNote(t('imagesSaving').replace('{n}',result.total));
  }
}
async function saveMedia(kind){
  if(busy.has('images')||!postItems?.length)return;
  if(!await syncTab())return;
  const code=instagramCode(current);
  if(!code||code!==postRead||current!==pageURL){imagesNote(t('imagesOpenPost'),true);return;}
  const chosen=postItems.filter(i=>kind==='all'||(kind==='video')===i.video);
  if(!chosen.length)return;
  busy.add('images');renderImages();imagesNote(t('connecting'));
  try{
    const videoIndexes=chosen.map((i,n)=>i.video?n+1:0).filter(Boolean);
    const result=await send('save_images',current,undefined,{images:chosen.map(i=>i.url),...(videoIndexes.length?{video_indexes:videoIndexes}:{}),...(postAuthor?{author:postAuthor}:{})});
    connection(result);
    if(!result.ok){imagesNote(t(result.code),true);return;}
    imagesBatch=result.task_id;imagesNote(t('imagesSaving').replace('{n}',result.total));
    void followImages(result.task_id);
  }finally{busy.delete('images');renderImages();}
}
$('save-all').onclick=()=>saveMedia('all');$('save-photos').onclick=()=>saveMedia('image');$('save-videos').onclick=()=>saveMedia('video');
$('images-reveal').onclick=async()=>{if(!imagesBatch)return;const result=await send('images_reveal',undefined,imagesBatch);if(!result.ok)imagesNote(t(result.code),true);};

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
resolutionPicker=initResolutionPicker();audioFormat();measureClip();
$('source-hint').onclick=()=>{$('source-details').hidden=!$('source-details').hidden;};
document.addEventListener('keydown',e=>{if(e.key==='Escape')$('source-details').hidden=true;});
showActivity();await syncTab();await refresh();

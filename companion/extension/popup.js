import {t,validUrl} from './messages.js';
document.documentElement.lang=chrome.i18n.getUILanguage();
for(const node of document.querySelectorAll('[data-i18n]'))node.textContent=t(node.dataset.i18n);
const $=id=>document.getElementById(id);let current='',lastAction='enqueue';
async function command(command,retry=false){
  if(command!=='ping'){lastAction=command;$('enqueue').disabled=true;$('open').disabled=true;$('retry').hidden=true;}
  let result;try{result=await chrome.runtime.sendMessage({command,url:command==='ping'?undefined:current,retry});}catch{result={ok:false,code:'HOST_ERROR'};}
  const connected=result?.connected===true;$('connection').textContent=t(connected?'connected':result?.code==='APP_CLOSED'?'closed':'missing');$('connection').className=connected?'connected':'';
  $('pending').textContent=connected&&Number.isInteger(result?.pending)?t('pending')+result.pending:'';
  if(command==='ping'&&!connected){$('result').textContent=t(result?.code);$('result').className='error';}
  if(command!=='ping'){$('result').textContent=result?.ok?t(command==='enqueue'?'accepted':'opened'):t(result?.code);$('result').className=result?.ok?'':'error';$('retry').hidden=!!result?.ok;}
  const valid=validUrl(current);$('enqueue').disabled=!valid;$('open').disabled=!valid;return result;
}
$('enqueue').onclick=()=>command('enqueue');$('open').onclick=()=>command('open');$('retry').onclick=()=>command(lastAction,true);
const [tab]=await chrome.tabs.query({active:true,currentWindow:true});current=tab?.url||'';$('title').textContent=tab?.title||'Horizonte Downloader';$('url').textContent=current||t('invalid');
if(!validUrl(current))$('result').textContent=t('invalid');
await command('ping');
setInterval(()=>command('ping'),3000);
// Never restore a stale success/count from a previous application session.

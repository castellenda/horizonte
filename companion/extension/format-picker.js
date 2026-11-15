import {t} from './messages.js';
const icons={monitor:'<svg viewBox="0 0 20 20" aria-hidden="true"><rect x="2" y="3" width="16" height="11" rx="2"/><path d="M10 14v3M6 17h8"/></svg>',video:'<svg viewBox="0 0 20 20" aria-hidden="true"><rect x="2" y="4" width="12" height="12" rx="2"/><path d="m14 8 4-3v10l-4-3"/></svg>',audio:'<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M8 14V4l9-2v10M8 7l9-2"/><ellipse cx="5" cy="15" rx="3" ry="2"/><ellipse cx="14" cy="13" rx="3" ry="2"/></svg>'};
function initPicker(selectId,triggerId,menuId,label,values,text,icon){
 const select=document.getElementById(selectId),trigger=document.getElementById(triggerId),menu=document.getElementById(menuId);
 menu.setAttribute('aria-label',t(label));
 const items=values.map(value=>{const button=document.createElement('button');button.type='button';button.className='format-option';button.role='option';button.dataset.value=value;if(selectId==='file-format')button.dataset.format=value;button.tabIndex=-1;button.innerHTML=icons[icon(value)];button.append(document.createTextNode(text(value)));menu.append(button);button.onclick=()=>{select.value=value;select.dispatchEvent(new Event('change'));close(true);};return button;});
 function arrow(){const chevron=trigger.querySelector('.format-chevron');chevron.dataset.direction=!menu.hidden&&menu.classList.contains('above')?'up':'down';}
 function render(){const value=select.value;trigger.innerHTML=icons[icon(value)]+'<span class="format-value"></span><svg class="format-chevron" viewBox="0 0 20 20" aria-hidden="true"><path d="m5 8 5 5 5-5"/></svg>';trigger.querySelector('.format-value').textContent=selectId==='file-format'?value.toUpperCase():text(value);arrow();trigger.setAttribute('aria-label',t(label)+': '+(selectId==='file-format'?value.toUpperCase():text(value)));for(const b of items)b.setAttribute('aria-selected',String(b.dataset.value===value));}
 function close(focus=false){menu.hidden=true;trigger.setAttribute('aria-expanded','false');arrow();if(focus&&!trigger.disabled)trigger.focus();}
 function open(){if(trigger.disabled)return;document.dispatchEvent(new CustomEvent('download-picker-open',{detail:triggerId}));menu.hidden=false;trigger.setAttribute('aria-expanded','true');menu.classList.remove('above');menu.classList.toggle('above',trigger.getBoundingClientRect().bottom+4+menu.getBoundingClientRect().height>innerHeight);arrow();items[values.indexOf(select.value)].focus();}
 trigger.onclick=()=>menu.hidden?open():close();select.addEventListener('change',render);
 trigger.addEventListener('keydown',e=>{if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();open();}});
 menu.addEventListener('keydown',e=>{let n=items.indexOf(document.activeElement);if(['ArrowDown','ArrowUp','Home','End'].includes(e.key)){e.preventDefault();n=e.key==='Home'?0:e.key==='End'?items.length-1:(n+(e.key==='ArrowDown'?1:items.length-1))%items.length;items[n].focus();}if(['Enter',' '].includes(e.key)&&n>=0){e.preventDefault();items[n].click();}if(e.key==='Escape'){e.preventDefault();close(true);}if(e.key==='Tab')close();});
 document.addEventListener('pointerdown',e=>{if(!menu.contains(e.target)&&!trigger.contains(e.target))close();});
 document.addEventListener('click',e=>{if(!menu.contains(e.target)&&!trigger.contains(e.target))close();});
 trigger.parentElement.addEventListener('focusout',e=>{if(!trigger.parentElement.contains(e.relatedTarget))close();});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){e.preventDefault();close(true);}});
 document.addEventListener('download-picker-open',e=>{if(e.detail!==triggerId)close();});
 render();return {close,refresh(){for(const b of items)b.lastChild.textContent=text(b.dataset.value);render();},setDisabled(disabled){select.disabled=disabled;trigger.disabled=disabled;if(disabled)close();}};
}
export function initFormatPicker(){return initPicker('file-format','format-trigger','format-menu','fileFormat',['mp4','mkv','mp3','m4a'],value=>value.toUpperCase()+' · '+t(['mp3','m4a'].includes(value)?'audioKind':'videoKind'),value=>['mp3','m4a'].includes(value)?'audio':'video');}
// v1.0.4: "best" shows the video's own top resolution when the page tells it (4K, 1080p...).
let best='';
export const resolutionName=value=>value==='2160'?'4K':value+'p';
export function setBestResolution(height){best=height?resolutionName(String(height)):'';}
export function initResolutionPicker(){return initPicker('download-resolution','resolution-trigger','resolution-menu','resolution',['','2160','1440','1080','720','480','360'],value=>value?resolutionName(value):(best||t('bestResolution')),()=> 'monitor');}

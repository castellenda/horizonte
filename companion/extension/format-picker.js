import {t} from './messages.js';
const icons={video:'<svg viewBox="0 0 20 20" aria-hidden="true"><rect x="2" y="4" width="12" height="12" rx="2"/><path d="m14 8 4-3v10l-4-3"/></svg>',audio:'<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M8 14V4l9-2v10M8 7l9-2"/><ellipse cx="5" cy="15" rx="3" ry="2"/><ellipse cx="14" cy="13" rx="3" ry="2"/></svg>'};
export function initFormatPicker(){
 const select=document.getElementById('file-format'),trigger=document.getElementById('format-trigger'),menu=document.getElementById('format-menu');
 const formats=['mp4','mkv','mp3','m4a'];
 menu.setAttribute('aria-label',t('fileFormat'));
 const items=formats.map(format=>{const button=document.createElement('button');button.type='button';button.className='format-option';button.role='option';button.dataset.format=format;button.tabIndex=-1;button.innerHTML=icons[['mp3','m4a'].includes(format)?'audio':'video'];button.append(document.createTextNode(format.toUpperCase()+' · '+t(['mp3','m4a'].includes(format)?'audioKind':'videoKind')));menu.append(button);button.onclick=()=>{select.value=format;select.dispatchEvent(new Event('change'));close(true);};return button;});
 function arrow(){const icon=trigger.querySelector('.format-chevron');icon.dataset.direction=!menu.hidden&&menu.classList.contains('above')?'up':'down';}
 function render(){const value=select.value;trigger.innerHTML=icons[['mp3','m4a'].includes(value)?'audio':'video']+'<span class="format-value"></span><svg class="format-chevron" viewBox="0 0 20 20" aria-hidden="true"><path d="m5 8 5 5 5-5"/></svg>';trigger.querySelector('.format-value').textContent=value.toUpperCase();arrow();trigger.setAttribute('aria-label',t('fileFormat')+': '+value.toUpperCase());for(const b of items)b.setAttribute('aria-selected',String(b.dataset.format===value));}
 function close(focus=false){menu.hidden=true;trigger.setAttribute('aria-expanded','false');arrow();if(focus)trigger.focus();}
 function open(){menu.hidden=false;trigger.setAttribute('aria-expanded','true');menu.classList.remove('above');menu.classList.toggle('above',trigger.getBoundingClientRect().bottom+4+menu.getBoundingClientRect().height>innerHeight);arrow();items[formats.indexOf(select.value)].focus();}
 trigger.onclick=()=>menu.hidden?open():close();select.addEventListener('change',render);
 trigger.addEventListener('keydown',e=>{if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();open();}});
 menu.addEventListener('keydown',e=>{let n=items.indexOf(document.activeElement);if(['ArrowDown','ArrowUp','Home','End'].includes(e.key)){e.preventDefault();n=e.key==='Home'?0:e.key==='End'?3:(n+(e.key==='ArrowDown'?1:3))%4;items[n].focus();}if(['Enter',' '].includes(e.key)&&n>=0){e.preventDefault();items[n].click();}if(e.key==='Escape'){e.preventDefault();close(true);}if(e.key==='Tab')close();});
 document.addEventListener('pointerdown',e=>{if(!menu.contains(e.target)&&!trigger.contains(e.target))close();});
 // A click also covers keyboard activation of navigation outside this picker.
 document.addEventListener('click',e=>{if(!menu.contains(e.target)&&!trigger.contains(e.target))close();});
 trigger.parentElement.addEventListener('focusout',e=>{if(!trigger.parentElement.contains(e.relatedTarget))close();});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){e.preventDefault();close(true);}});render();
}

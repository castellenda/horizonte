// activeTab is granted by clicking the toolbar action; no browsing-history permission.
// Restrict fallback to normal browser windows (not detached DevTools/popups).
export async function readActivePage(api){
  try{
    let window=await api.windows.getCurrent();
    if(window.type!=='normal')window=await api.windows.getLastFocused({windowTypes:['normal']});
    if(window.type!=='normal'||!Number.isInteger(window.id))return null;
    const [tab]=await api.tabs.query({active:true,windowId:window.id});
    return tab??null;
  }catch{return null;}
}
export function restoreDraft(draft){
  const manual=draft?.manual===true&&typeof draft.url==='string'&&draft.url.length<=8192;
  // Auto URLs are snapshots, not durable input. Always resolve them from the browser.
  return {manual,url:manual?draft.url:'',scope:['video','playlist','mix'].includes(draft?.scope)?draft.scope:'video',limit:[10,20,50,100].includes(draft?.limit)?draft.limit:null};
}

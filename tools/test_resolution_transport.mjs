import assert from 'node:assert/strict';
const video='https://www.youtube.com/watch?v=abcdefghijk';
const listeners={},stored={},calls=[];let nextResult=null;
globalThis.chrome={i18n:{getUILanguage:()=> 'pt-BR'},runtime:{id:'owned',getURL:p=>'chrome-extension://owned/'+p,
 onConnect:{addListener:f=>listeners.connect=f},onMessage:{addListener:f=>listeners.message=f},onInstalled:{addListener(){}},onStartup:{addListener(){}},
 async sendNativeMessage(host,request){calls.push(structuredClone(request));return nextResult?await nextResult(request):{v:1,id:request.id,ok:true,connected:true,pending:1,task_ids:['a'.repeat(32)]};}},
 storage:{local:{async get(keys){if(typeof keys==='string')keys=[keys];return structuredClone(Object.fromEntries(keys.filter(k=>k in stored).map(k=>[k,stored[k]])));},async set(value){Object.assign(stored,structuredClone(value));},async remove(keys){for(const key of Array.isArray(keys)?keys:[keys])delete stored[key];}}},
 contextMenus:{onClicked:{addListener:f=>listeners.context=f},async removeAll(){},create(){}},action:{async setBadgeText(){},async setBadgeBackgroundColor(){},async setTitle(){}}};
await import('../companion/extension/background.js');
const send=(command,url,task_id,options={})=>new Promise(resolve=>listeners.message({command,url,task_id,...options},{id:'owned',url:'chrome-extension://owned/popup.html'},resolve));

let cases=0;
for(const scope of ['video','playlist','mix'])for(const height of [null,2160,1440,1080,720,480,360]){
 const result=await send('enqueue',scope==='mix'?video+'&list=RDabcdefghijk':scope==='playlist'?'https://www.youtube.com/playlist?list=PL123':video,undefined,{format:'mp4',download_type:scope,height,...(scope==='mix'?{mix_limit:10}:{})});assert(result.ok);assert.equal(calls.at(-1).height,height);cases++;
}
for(const height of [true,false,'1080',0,240,4320,{},[]]){const n=calls.length;assert.equal((await send('enqueue',video,undefined,{height})).code,'INVALID_MESSAGE');assert.equal(calls.length,n);cases++;}
nextResult=()=>{throw Error('disconnect')};await send('enqueue',video,undefined,{height:360});const first=stored.pendingDownload.id;await send('enqueue',video,undefined,{height:1080});assert.notEqual(stored.pendingDownload.id,first);const second=stored.pendingDownload.id;await send('enqueue',video,undefined,{height:1080});assert.equal(stored.pendingDownload.id,second);cases+=2;
nextResult=null;assert.equal((await send('transcribe',video,undefined,{speakers:false,timecodes:false,height:1080})).code,'INVALID_MESSAGE');cases++;
console.log(JSON.stringify({passed:true,cases}));

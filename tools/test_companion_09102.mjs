import assert from 'node:assert/strict';
import {describeSource,downloadURL} from '../companion/extension/source.js';
let cases=0;async function test(name,fn){await fn();cases++;console.log('PASS',name);}
const video='https://www.youtube.com/watch?v=abcdefghijk';
await test('ordinary video',()=>assert.equal(downloadURL(video),video));
await test('finite list defaults to video',()=>{const s=describeSource(video+'&list=PL123&index=5');assert(s.mixed);assert.equal(s.video,video);assert.equal(downloadURL(video+'&list=PL123','playlist'),'https://www.youtube.com/playlist?list=PL123');});
await test('Mix only downloads its individual video',()=>{const s=describeSource(video+'&list=RDabcdefghijk&start_radio=1');assert(s.mix);assert.equal(s.playlist,null);assert.equal(downloadURL(video+'&list=RDabcdefghijk'),video);});
await test('pure finite playlist is preserved',()=>assert.equal(downloadURL('https://www.youtube.com/playlist?list=PL123'),'https://www.youtube.com/playlist?list=PL123'));
await test('pure Mix cannot enumerate',()=>assert.equal(downloadURL('https://www.youtube.com/playlist?list=RD123'),null));
await test('short links and mobile watch normalize',()=>{assert.equal(downloadURL('https://youtu.be/abcdefghijk?list=PL123'),video);assert.equal(downloadURL('https://m.youtube.com/watch?v=abcdefghijk&start_radio=1&list=RD123'),video);});
await test('host spoof and unrelated query are untouched',()=>{for(const x of ['https://youtube.com.evil.invalid/watch?v=abcdefghijk&list=PL123','http://127.0.0.1/media?list=123'])assert.equal(downloadURL(x),x);});
await test('video id and playlist id are validated',()=>{assert.equal(describeSource('https://youtube.com/watch?v=not-an-id').video,null);assert.equal(describeSource(video+'&list=%3Cscript%3E').playlist,null);});

const listeners={},stored={},calls=[];let nextResult=null;
globalThis.chrome={i18n:{getUILanguage:()=> 'pt-BR'},runtime:{id:'owned',getURL:p=>'chrome-extension://owned/'+p,
 onConnect:{addListener:f=>listeners.connect=f},onMessage:{addListener:f=>listeners.message=f},onInstalled:{addListener(){}},onStartup:{addListener(){}},
 async sendNativeMessage(host,request){calls.push(structuredClone(request));return nextResult?await nextResult(request):{v:1,id:request.id,ok:true,connected:true,pending:1,task_ids:['a'.repeat(32)]};}},
 storage:{local:{async get(keys){if(typeof keys==='string')keys=[keys];return structuredClone(Object.fromEntries(keys.filter(k=>k in stored).map(k=>[k,stored[k]])));},async set(value){Object.assign(stored,structuredClone(value));},async remove(keys){for(const key of Array.isArray(keys)?keys:[keys])delete stored[key];}}},
 contextMenus:{onClicked:{addListener:f=>listeners.context=f},async removeAll(){},create(){}},action:{async setBadgeText(){},async setBadgeBackgroundColor(){},async setTitle(){}}};
await import('../companion/extension/background.js');
const send=(command,url,task_id,options={})=>new Promise(resolve=>listeners.message({command,url,task_id,...options},{id:'owned',url:'chrome-extension://owned/popup.html'},resolve));
await test('mixed video reaches protocol as individual URL',async()=>{const r=await send('enqueue',video+'&list=PL123');assert(r.ok);assert.equal(calls.at(-1).url,video);});
await test('Mix rejection does not call host or block next URL',async()=>{const n=calls.length;assert.equal((await send('enqueue','https://youtube.com/playlist?list=RD123')).code,'MIX_UNSUPPORTED');assert.equal(calls.length,n);assert((await send('enqueue','https://example.invalid/next')).ok);assert.equal(calls.at(-1).url,'https://example.invalid/next');});
await test('definitive rejection clears pending receipt',async()=>{nextResult=r=>({v:1,id:r.id,ok:false,code:'CHOICE_REQUIRED'});await send('enqueue','https://example.invalid/rejected');assert.equal(stored.pendingDownload,undefined);nextResult=null;assert((await send('enqueue','https://example.invalid/recovered')).ok);});
await test('uncertain transport retry reuses request id',async()=>{nextResult=()=>{throw Error('disconnected');};assert.equal((await send('enqueue','https://example.invalid/uncertain')).code,'HOST_ERROR');const id=stored.pendingDownload.id;nextResult=null;await send('enqueue','https://example.invalid/uncertain');assert.equal(calls.at(-1).id,id);assert.equal(stored.pendingDownload,undefined);});
await test('new URL never reuses an old uncertain URL',async()=>{nextResult=()=>{throw Error('disconnect');};await send('enqueue','https://example.invalid/old');const old=stored.pendingDownload.id;nextResult=null;await send('enqueue','https://example.invalid/new');assert.notEqual(calls.at(-1).id,old);assert.equal(calls.at(-1).url,'https://example.invalid/new');});
await test('serial mutations preserve order, status stays responsive',async()=>{let release;nextResult=r=>r.url?.endsWith('/first')?new Promise(resolve=>release=()=>resolve({v:1,id:r.id,ok:true,connected:true,pending:0,task_ids:['a'.repeat(32)]})):{v:1,id:r.id,ok:true,connected:true,pending:0,task_ids:['b'.repeat(32)]};const a=send('enqueue','https://example.invalid/first');while(!release)await new Promise(r=>setTimeout(r,0));const b=send('enqueue','https://example.invalid/second');assert((await send('ping')).connected);release();await Promise.all([a,b]);assert.equal(calls.at(-1).url,'https://example.invalid/second');nextResult=null;});
await test('task actions carry only the correct task id',async()=>{for(const command of ['retry','play','reveal']){await send(command,undefined,'a'.repeat(32));assert.equal(calls.at(-1).task_id,'a'.repeat(32));assert.equal(calls.at(-1).url,undefined);}});
await test('unauthorized origin never sends to host',async()=>{const n=calls.length;const r=await new Promise(resolve=>listeners.message({command:'ping'},{id:'other',url:'https://evil.invalid'},resolve));assert.equal(r.code,'INVALID_ORIGIN');assert.equal(calls.length,n);});
const {t}=await import('../companion/extension/messages.js');
await test('four languages include all new controls and limits',()=>{for(const language of ['pt-BR','en','es','de']){chrome.i18n.getUILanguage=()=>language;for(const key of ['enqueue','usePage','urlLabel','scopeLabel','videoOnly','playlistOnly','manualURL','mixLimit','MIX_UNSUPPORTED'])assert.notEqual(t(key),t('error'));}});
await test('transcription receipt and options stay separate from uncertain download',async()=>{
 nextResult=()=>{throw Error('disconnect');};await send('enqueue','https://example.invalid/d');const id=stored.pendingDownload.id;
 nextResult=r=>({v:1,id:r.id,ok:true,connected:true,pending:0,persisted:true,task_id:'c'.repeat(32)});
 const r=await send('transcribe',video+'&list=RDabcdefghijk',undefined,{speakers:true,timecodes:false});assert(r.ok);assert.equal(calls.at(-1).url,video);assert.equal(calls.at(-1).speakers,true);assert.equal(calls.at(-1).timecodes,false);assert.equal(stored.lastTranscription.id,'c'.repeat(32));assert.equal(stored.pendingDownload.id,id);assert.equal(stored.pendingTranscription,undefined);nextResult=null;
});
await test('a pending transcription request does not block downloads',async()=>{
 let release;nextResult=r=>r.command==='transcribe'?new Promise(resolve=>release=()=>resolve({v:1,id:r.id,ok:true,connected:true,pending:0,persisted:true,task_id:'d'.repeat(32)})):{v:1,id:r.id,ok:true,connected:true,pending:0,task_ids:['e'.repeat(32)]};
 const a=send('transcribe',video,undefined,{speakers:false,timecodes:true});while(!release)await new Promise(r=>setTimeout(r,0));assert((await send('enqueue','https://example.invalid/concurrent')).ok);release();await a;nextResult=null;
});
await test('all transcript languages cover states, actions and errors',()=>{for(const language of ['pt-BR','en','es','de']){chrome.i18n.getUILanguage=()=>language;for(const key of ['transcribe','transcriptionOptions','identifySpeakers','includeTimecodes','startTranscription','copyTranscript','transcriptionCompleted','ADVANCED_LANGUAGE_UNSUPPORTED','TRANSCRIPTION_BUSY','COPY_FAILED','COPY_EXPIRED'])assert.notEqual(t(key),t('error'));}});
await test('format and Mix limit survive background transport',async()=>{
 for(const format of ['mp4','mkv','mp3','m4a']){assert((await send('enqueue',video,undefined,{format,download_type:'video'})).ok);assert.equal(calls.at(-1).format,format);}
 for(const mix_limit of [10,20,50,100]){assert((await send('enqueue',video+'&list=RDabcdefghijk',undefined,{format:'m4a',download_type:'mix',mix_limit})).ok);assert.equal(calls.at(-1).mix_limit,mix_limit);assert.equal(calls.at(-1).download_type,'mix');assert(calls.at(-1).url.includes('&list=RD'));}
});
await test('format changes never reuse an uncertain receipt',async()=>{
 nextResult=()=>{throw Error('disconnect')};await send('enqueue',video,undefined,{format:'mp4',download_type:'video'});const first=stored.pendingDownload.id;
 nextResult=null;await send('enqueue',video,undefined,{format:'mp3',download_type:'video'});assert.notEqual(calls.at(-1).id,first);assert.equal(calls.at(-1).format,'mp3');
});
await test('conservative contextual detection avoids radio-only false positives',()=>{
 assert.equal(describeSource(video+'&start_radio=1').collection,false);
 assert.equal(describeSource(video+'&list=PL123&start_radio=1').mix,false);
 assert.equal(describeSource(video+'&list=unknown').collection,false);
 assert.equal(describeSource(video+'&list=RDabcdefghijk').mixURL,video+'&list=RDabcdefghijk');
 assert.equal(describeSource('https://youtube.com.evil.invalid/watch?v=abcdefghijk&list=RDabcdefghijk').collection,false);
});
console.log(JSON.stringify({passed:true,cases}));

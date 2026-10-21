// Conservative URL context; no request or download is performed for detection.
export function describeSource(value){
  let url;try{url=new URL(value);}catch{return {video:value,playlist:null,mixed:false,mix:false,collection:false,mixURL:null};}
  const host=url.hostname.toLowerCase();
  const youtube=['youtube.com','www.youtube.com','m.youtube.com','music.youtube.com'].includes(host),short=['youtu.be','www.youtu.be'].includes(host);
  if(!youtube&&!short)return {video:value,playlist:null,mixed:false,mix:false,collection:false,mixURL:null};
  const candidate=short?url.pathname.split('/')[1]:url.searchParams.get('v')||(/^\/(shorts|live|embed)\//.test(url.pathname)?url.pathname.split('/')[2]:null);
  const id=/^[a-zA-Z0-9_-]{11}$/.test(candidate||'')?candidate:null;
  const list=url.searchParams.get('list')||'',validList=/^[a-zA-Z0-9_-]{2,200}$/.test(list);
  const mix=validList&&list.startsWith('RD');
  // RDMM and typed RD recommendations are extractor-supported Mix identities.
  // start_radio alone never turns an ordinary playlist or video into a Mix.
  const mixKnown=mix&&(list==='RDMM'||/^RD[a-zA-Z0-9_-]{11,}$/.test(list));
  const context=youtube&&['/watch','/playlist'].includes(url.pathname)||short;
  const playlist=context&&validList&&!mix&&/^(PL|UU|LL|FL|UL|OLAK5uy_)/.test(list)?'https://www.youtube.com/playlist?list='+encodeURIComponent(list):null;
  const mixURL=context&&mixKnown&&id?'https://www.youtube.com/watch?v='+id+'&list='+encodeURIComponent(list):null;
  const collection=!!playlist||!!mixURL;
  return {video:id?'https://www.youtube.com/watch?v='+id:null,playlist,mixed:!!id&&collection,mix,collection,mixURL};
}
export function downloadURL(value,scope='video'){
  const source=describeSource(value);
  if(scope==='mix')return source.mixURL;
  if(scope==='playlist')return source.playlist;
  return source.video||source.playlist;
}

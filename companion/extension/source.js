// Decide scope before sending a URL; the downloader itself stays unchanged.
export function describeSource(value){
  let url;try{url=new URL(value);}catch{return {video:value,playlist:null,mixed:false,mix:false};}
  const host=url.hostname.toLowerCase();
  const youtube=['youtube.com','www.youtube.com','m.youtube.com','music.youtube.com'].includes(host),short=['youtu.be','www.youtu.be'].includes(host);
  if(!youtube&&!short)return {video:value,playlist:null,mixed:false,mix:false};
  const candidate=short?url.pathname.split('/')[1]:url.searchParams.get('v')||(/^\/(shorts|live|embed)\//.test(url.pathname)?url.pathname.split('/')[2]:null);
  const id=/^[a-zA-Z0-9_-]{11}$/.test(candidate||'')?candidate:null;
  const list=url.searchParams.get('list');
  const mix=!!list&&(/^(RD|UL)/.test(list)||url.searchParams.get('start_radio')==='1');
  const playlist=list&&!mix&&/^[a-zA-Z0-9_-]+$/.test(list)?'https://www.youtube.com/playlist?list='+encodeURIComponent(list):null;
  return {video:id?'https://www.youtube.com/watch?v='+id:null,playlist,mixed:!!id&&!!list,mix};
}

export function downloadURL(value,scope='video'){
  const source=describeSource(value);
  if(scope==='playlist')return source.playlist;
  return source.video||source.playlist;
}

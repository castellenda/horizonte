"""Explicit opt-in integration check; retains owned fixtures and evidence under logs. Run from candidate/source."""
import contextlib,http.server,json,os,socketserver,subprocess,tempfile,threading,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from app import worker
from app.partial_download import create
from app.catalog import summarize
from app.playlists import select_playlist_format
from yt_dlp import YoutubeDL
from app.paths import media_tools
root=Path(os.environ.get('HORIZONTE_PROJECT_ROOT',str(Path.home()/'Developer/Horizonte-Downloader')))/'logs/macos-v1-0-1-r1';root.mkdir(exist_ok=True)
ffmpeg,ffprobe=media_tools()
fixture=root/'owned-interval-20s.mp4'
if not fixture.exists():
 subprocess.run([ffmpeg,'-nostdin','-v','error','-f','lavfi','-i','testsrc2=size=1280x720:rate=30:duration=20','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=20','-c:v','libx264','-preset','ultrafast','-crf','18','-g','90','-c:a','aac','-movflags','+faststart',str(fixture)],check=True)
class Handler(http.server.SimpleHTTPRequestHandler):
 sent=0
 def __init__(self,*a,**k):super().__init__(*a,directory=str(root),**k)
 def log_message(self,*a):pass
 def send_head(self):
  file=Path(self.translate_path(self.path));size=file.stat().st_size;f=file.open('rb');start=0;end=size-1
  if self.headers.get('Range'):
   value=self.headers['Range'].removeprefix('bytes=').split('-');start=int(value[0] or 0);end=min(int(value[1] or end),end)
   self.send_response(206);self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
  else:self.send_response(200)
  self.send_header('Content-Type','video/mp4');self.send_header('Content-Length',str(end-start+1));self.send_header('Accept-Ranges','bytes');self.end_headers();f.seek(start);self.remaining=end-start+1;return f
 def copyfile(self,src,dst):
  try:
   while self.remaining:
    b=src.read(min(65536,self.remaining))
    if not b:break
    dst.write(b);self.remaining-=len(b);Handler.sent+=len(b)
  except (BrokenPipeError,ConnectionResetError):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/{fixture.name}'
os.environ['DOWNLOADER_DATA']=str(root/'state')
results=[]
try:
 with YoutubeDL({'quiet':True,'cachedir':False}) as ydl: info=ydl.extract_info(url,download=False)
 # Generic HTTP extractor has no authoritative duration. Supply it only via a test-owned extractor override,
 # preserving the actual yt-dlp FFmpeg downloader and real HTTP range transport.
 original=YoutubeDL.extract_info
 def owned(self,url_,*args,**kwargs):
  if url_==url:
   kwargs['download']=False;data=original(self,url_,*args,**kwargs);data.update(duration=20,id='owned-interval-20s')
   for fmt in data.get('formats',[]):fmt.update(vcodec='h264',acodec='aac',height=720,width=1280)
   if args and args[0]:raise RuntimeError('unexpected positional download')
   return self.process_ie_result(data,download=True) if intended[0] else data
  return original(self,url_,*args,**kwargs)
 # Wrap using original signature instead, so only metadata fields are deterministic for our own fixture.
 def owned(self,url_,download=True,*args,**kwargs):
  if url_!=url:return original(self,url_,download,*args,**kwargs)
  data=original(self,url_,False,*args,**kwargs);data.update(duration=20,id='owned-interval-20s')
  for fmt in data.get('formats',[]):fmt.update(vcodec='h264',acodec='aac',height=720,width=1280)
  return self.process_ie_result(data,download=True) if download else data
 YoutubeDL.extract_info=owned
 info.update(duration=20,id='owned-interval-20s')
 for fmt in info.get('formats',[]):fmt.update(vcodec='h264',acodec='aac',height=720,width=1280)
 catalog=summarize(info)
 from unittest.mock import patch
 for kind,container,start,end in [('video','mp4','00:05','00:10'),('video','mkv','00:10','00:15'),('audio','mp3','00:05','00:10'),('audio','m4a','00:05','00:10'),('audio','wav','00:05','00:10')]:
  selected,plan=select_playlist_format(catalog,kind,container,720 if kind=='video' else None)
  job=dict(action='download',url=url,destination=str(root/'downloads'),kind=kind,container=container,height=720,plan=plan,selected_has_video=selected['has_video'],clip=create(url,'owned-interval-20s',20,start,end))
  before=Handler.sent
  try:
   result=worker.execute(job);results.append(dict(kind=kind,container=container,range=[start,end],result=result,transport_bytes=Handler.sent-before,source_bytes=fixture.stat().st_size))
  except Exception as e:results.append(dict(kind=kind,container=container,error=str(e)));raise
finally:
 server.shutdown();(root/'partial-real-results.json').write_text(json.dumps(results,indent=2))

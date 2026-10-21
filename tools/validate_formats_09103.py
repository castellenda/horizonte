import os,sys,json,subprocess,threading,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
base=ROOT/'data/companion-09103/formats-source';base.mkdir(parents=True,exist_ok=True)
os.environ['DOWNLOADER_DATA']=str(base/'state')
payload=(ROOT/'data/companion-0910/source-parallel/video.mp4').read_bytes()
hls=base/'hls';hls.mkdir(exist_ok=True)
if not (hls/'stream.m3u8').exists():subprocess.run([str(ROOT/'bin/ffmpeg.exe'),'-nostdin','-v','error','-i',str(ROOT/'data/companion-0910/source-parallel/video.mp4'),'-c','copy','-hls_time','2','-hls_list_size','0',str(hls/'stream.m3u8')],check=True)
(hls/'master.m3u8').write_text('#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=500000,RESOLUTION=320x180,CODECS="avc1.64000c,mp4a.40.2"\nstream.m3u8\n',encoding='utf-8')
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):self.serve(False)
 def do_HEAD(self):self.serve(True)
 def serve(self,head):
  name=self.path.split('?')[0].rsplit('/',1)[-1];data=(hls/name).read_bytes() if (hls/name).is_file() else payload
  self.send_response(200);self.send_header('Content-Type','application/vnd.apple.mpegurl' if name.endswith('.m3u8') else 'video/mp2t' if name.endswith('.ts') else 'video/mp4');self.send_header('Content-Length',str(len(data)));self.end_headers()
  if not head:self.wfile.write(data)
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
from app import worker
from app.catalog import summarize
from app.playlist_queue import QueueFile,run_queue
from app.playlists import playlist_summary
from yt_dlp import YoutubeDL
from unittest.mock import patch,MagicMock
report={'passed':False,'formats':[],'mix':[]}
try:
 for fmt in ('mp4','mkv','mp3','m4a'):
  job={'action':'queued_download','url':f'http://127.0.0.1:{server.server_port}/master.m3u8?case={fmt}','kind':'audio' if fmt in ('mp3','m4a') else 'video','container':fmt,'height':None,'destination':str(base/fmt)}
  events=[]
  with patch('app.worker.emit',side_effect=lambda e,**v:events.append((e,v))):worker.execute(job)
  result=next(v for e,v in events if e=='complete');path=Path(result['path']);assert path.suffix=='.'+fmt
  probe=json.loads(subprocess.check_output([str(ROOT/'bin/ffprobe.exe'),'-v','error','-show_format','-show_streams','-of','json',str(path)]))
  types=[s['codec_type'] for s in probe['streams']];assert 'audio' in types
  assert ('video' in types)==(fmt in ('mp4','mkv'));assert result['verification']['decoded_without_errors']
  report['formats'].append({'format':fmt,'path':str(path),'streams':types,'bytes':path.stat().st_size})
 for limit in (10,20):
  mix_url='https://www.youtube.com/watch?v=abcdefghijk&list=RDabcdefghijk'
  entries=[{'id':str(i),'url':f'http://127.0.0.1:{server.server_port}/master.m3u8?mix={limit}-{i}','title':f'Controlled {i}'} for i in range(limit+3)]
  entries[2]['availability']='private'
  # Only enumeration is mocked; all accessible transfers below use real yt-dlp,
  # planner, original sequential playlist queue, FFmpeg and media verification.
  ydl=MagicMock();ydl.__enter__.return_value=ydl;ydl.extract_info.return_value={'_type':'playlist','title':f'Mix {limit}','entries':iter(entries)}
  events=[]
  with patch('yt_dlp.YoutubeDL',return_value=ydl),patch('app.worker.emit',side_effect=lambda e,**v:events.append((e,v))):worker.execute({'action':'analyze','url':mix_url,'scope':'mix','mix_limit':limit})
  playlist=next(v['playlist'] for e,v in events if e=='playlist')
  assert len(playlist['items'])==limit
  queue=QueueFile.create(playlist,[i['index'] for i in playlist['items'] if i['available']],{'kind':'audio','container':'m4a','height':None},str(base/f'mix-{limit}'))
  def metadata(url):
   with YoutubeDL({'quiet':True,'noplaylist':True}) as y:return summarize(y.extract_info(url,download=False))
  with patch('app.worker.emit',side_effect=lambda *a,**v:None):state=run_queue(queue,metadata,worker.execute,lambda *a,**v:None)
  assert state['status']=='complete';assert len(state['items'])==limit-1
  assert all(Path(i['result']['path']).suffix=='.m4a' for i in state['items'])
  report['mix'].append({'limit':limit,'enumerated':playlist['count'],'unavailable':1,'verified':len(state['items']),'format':'m4a','manifest':str(queue.path)})
 report['passed']=True
except Exception:
 import traceback;report['error']=traceback.format_exc()
finally:
 server.shutdown();(base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps(report));sys.exit(0 if report['passed'] else 1)

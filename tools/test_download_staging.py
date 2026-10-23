import os,sys,json,subprocess,http.server,threading,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'data/rc-staging-final';O.mkdir(exist_ok=True);H=O/'hls';H.mkdir(exist_ok=True)
ffmpeg=R/'bin/ffmpeg.exe';fixture=R.parent/'Relatorios/Testes/fixtures/video.mp4'
subprocess.run([str(ffmpeg),'-nostdin','-y','-v','error','-i',str(fixture),'-c','copy','-hls_time','2','-hls_list_size','0',str(H/'stream.m3u8')],check=True,creationflags=0x8000000)
(H/'master.m3u8').write_text('#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=500000,RESOLUTION=320x180,CODECS="avc1.64000c,mp4a.40.2"\nstream.m3u8\n')
class Handler(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*a,**k):super().__init__(*a,directory=str(H),**k)
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',DOWNLOADER_DATA=str(O/'state'));outputs={};report=dict(passed=False,cases=[])
try:
 for fmt in ('mp4','mkv','mp3','m4a','mp4'):
  job=dict(action='queued_download',url=f'http://127.0.0.1:{server.server_port}/master.m3u8',kind='video' if fmt in ('mp4','mkv') else 'audio',container=fmt,height=None,destination=str(O/'downloads'))
  path=O/'job.json';path.write_text(json.dumps(job));p=subprocess.run([sys.executable,'-B',str(R/'main.py'),'--worker',str(path)],cwd=R,env=env,capture_output=True,timeout=90)
  (O/(fmt+'-'+str(len(report['cases']))+'.log')).write_bytes(p.stdout+p.stderr)
  events=[json.loads(line) for line in p.stdout.splitlines() if line.startswith(b'{')]
  done=next((e for e in events if e.get('event')=='complete'),None);assert p.returncode==0 and done,events[-3:]
  for existing,digest in outputs.items():assert existing.is_file() and hashlib.sha256(existing.read_bytes()).hexdigest()==digest,existing
  output=Path(done['path']);outputs[output]=hashlib.sha256(output.read_bytes()).hexdigest()
  assert done['verification']['decoded_without_errors'];report['cases'].append(dict(format=fmt,path=str(output),all_previous_files_preserved=True))
 report['passed']=True
finally:
 server.shutdown();(O/'validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))

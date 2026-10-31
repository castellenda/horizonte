"""Explicit opt-in integration check; retains owned fixtures and evidence under logs. Run from candidate/source."""
import os,sys,time,json,signal,subprocess,threading,http.server
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from app.partial_download import create,cleanup_cancelled
root=Path(os.environ.get('HORIZONTE_PROJECT_ROOT',str(Path.home()/'Developer/Horizonte-Downloader')))/'logs/macos-v1-0-1-r1';state=root/'cancellation-state';state.mkdir(exist_ok=True)
fixture=root/'owned-interval-20s.mp4'
class Handler(http.server.BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_HEAD(self):self.respond(False)
 def do_GET(self):self.respond(True)
 def respond(self,body):
  size=fixture.stat().st_size;a,b=0,size-1
  if self.headers.get('Range'):
   bits=self.headers['Range'].removeprefix('bytes=').split('-');a=int(bits[0] or 0);b=min(int(bits[1] or b),b);self.send_response(206);self.send_header('Content-Range',f'bytes {a}-{b}/{size}')
  else:self.send_response(200)
  self.send_header('Content-Length',str(b-a+1));self.send_header('Content-Type','video/mp4');self.send_header('Accept-Ranges','bytes');self.end_headers()
  if body:
   with fixture.open('rb') as f:
    f.seek(a)
    try:
     while a<=b:
      buf=f.read(min(32768,b-a+1))
      if not buf:break
      self.wfile.write(buf);self.wfile.flush();a+=len(buf);time.sleep(.015)
    except (BrokenPipeError,ConnectionResetError):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/owned.mp4'
code='''import sys
from yt_dlp import YoutubeDL
original=YoutubeDL.extract_info
def owned(self,url,download=True,*a,**kw):
 data=original(self,url,False,*a,**kw);data.update(duration=20,id='owned')
 for f in data.get('formats',[]):f.update(vcodec='h264',acodec='aac',height=720)
 return self.process_ie_result(data,download=True) if download else data
YoutubeDL.extract_info=owned
from app.worker import main
raise SystemExit(main(sys.argv[1]))
'''
processes=[];jobs=[];handles=[]
def launch(job,name):
 path=root/(name+'.json');path.write_text(json.dumps(job));log=(root/(name+'.log')).open('w');handles.append(log)
 proc=subprocess.Popen([sys.executable,'-B','-c',code,str(path)],env=dict(os.environ,DOWNLOADER_DATA=str(state),PYTHONDONTWRITEBYTECODE='1'),stdout=log,stderr=log);processes.append(proc);return proc
try:
 for start,end in [('00:05','00:10'),('00:10','00:15')]:
  jobs.append(dict(action='download',url=url,destination=str(root/'cancellation-downloads'),kind='video',container='mp4',height=720,selected_has_video=True,plan=dict(format='mp4',expect_video=True,expect_audio=True),clip=create(url,'owned',20,start,end)))
 a=launch(jobs[0],'cancel-a');b=launch(jobs[1],'cancel-b')
 deadline=time.monotonic()+30
 while time.monotonic()<deadline:
  child=subprocess.run(['/usr/bin/pgrep','-P',str(a.pid)],capture_output=True,text=True)
  if child.returncode==0:break
  if a.poll() is not None:raise RuntimeError('first task ended before cancellation')
  time.sleep(.05)
 else:raise TimeoutError('FFmpeg child did not start')
 time.sleep(.2);os.killpg(a.pid,signal.SIGKILL);a.wait(timeout=10);cleanup_cancelled(jobs[0],state)
 assert b.wait(timeout=90)==0,'other task failed'
 first=state/'download-temporary/partial'/jobs[0]['clip']['task_id'];second=state/'download-temporary/partial'/jobs[1]['clip']['task_id']
 assert not first.exists() and not second.exists()
 retry=launch(jobs[0],'cancel-a-resumed');assert retry.wait(timeout=90)==0
 records=[json.loads((state/'partial-downloads'/(j['clip']['task_id']+'.json')).read_text()) for j in jobs]
 assert all(Path(x['output']).is_file() for x in records);assert records[0]['output']!=records[1]['output']
 result=dict(passed=True,cancelled_process=a.pid,other_process=b.pid,ids=[j['clip']['task_id'] for j in jobs],cancelled_task_resumed_same_id=True,other_task_completed=True,temporary_directories_removed=True,records=records)
 (root/'cancellation-real-results.json').write_text(json.dumps(result,indent=2))
finally:
 for proc in processes:
  if proc.poll() is None:
   try:os.killpg(proc.pid,signal.SIGKILL)
   except ProcessLookupError:proc.kill()
 for handle in handles:handle.close()
 server.shutdown()

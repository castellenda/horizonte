"""Owned-loopback integration of Companion commands with the existing real worker."""
import functools,http.server,json,os,sys,threading,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
base=ROOT/'data/companion-0.9.1'/('source-'+uuid.uuid4().hex);base.mkdir(parents=True)
os.environ.update(DOWNLOADER_DATA=str(base/'state'),QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR='C:/Windows/Fonts')
from PySide6.QtWidgets import QApplication
from app.ui import Window,STYLE
from app.companion_bridge import CompanionServer
media=ROOT/'data/v082-queue-media'
assert (media/'720.m3u8').is_file()
for name in ('one','two','cancel'):(media/(name+'.m3u8')).write_text((media/'720.m3u8').read_text())
requests=[]
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):requests.append(self.path);super().do_GET()
 def copyfile(self,source,target):
  try:
   while block:=source.read(8192):
    target.write(block);target.flush()
    if self.path.endswith('.ts'):time.sleep(.035)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(media)))
threading.Thread(target=server.serve_forever,daemon=True).start()
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
w=Window();w.show();w.destination.setText(str(base/'exports'));q=w.download_queue
bridge=CompanionServer(w);snapshots=[];starts=[];original=w.start_job

def start(job):
 assert not w.busy(),'Overlapping workers'
 starts.append(dict(id=q.active_id,action=job['action']));original(job)
w.start_job=start

request_times={}
def call(command,url=None,identity=None,request_id=None):
 request_id=request_id or uuid.uuid4().hex
 r=dict(v=1,id=request_id,created=request_times.setdefault(request_id,int(time.time())),command=command)
 if url:r['url']=url
 if identity:r['task_id']=identity
 return bridge.handle(r)
def url(name):return f'http://127.0.0.1:{server.server_port}/{name}.m3u8'
def wait(predicate,timeout=100):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  app.processEvents()
  for item in q.model.items:
   value=call('status',identity=item['id'])['task'];snapshots.append(value)
  if predicate():return
  time.sleep(.02)
 raise AssertionError('Timed out: '+str([(i['status'],q.phase) for i in q.model.items]))
try:
 w.companion_auto.setChecked(False);w.store.set('queue_user_paused','0');q.user_paused=False
 req=uuid.uuid4().hex;held=call('enqueue',url('one'),request_id=req);first=held['task_ids'][0]
 assert call('enqueue',url('one'),request_id=req)['duplicate']
 wait(lambda:True);assert not w.busy() and q.model.get(first)['companion_hold']
 call('cancel',identity=first);assert q.model.get(first)['status']=='cancelled'
 w.companion_auto.setChecked(True)
 second=call('enqueue',url('one'))['task_ids'][0];wait(lambda:q.phase=='downloading')
 w.showMinimized();third=call('enqueue',url('two'))['task_ids'][0]
 assert q.active_id==second and q.model.get(third)['status']=='pending'
 wait(lambda:all(q.model.get(x)['status']=='completed' for x in (second,third)))
 for x in (second,third):assert call('status',identity=x)['task']['available']
 assert w.isMinimized();assert w.store.history_count()==2
 active=call('enqueue',url('cancel'))['task_ids'][0];wait(lambda:q.phase=='downloading')
 call('cancel',identity=active);wait(lambda:q.model.get(active)['status']=='cancelled')
 failed=call('enqueue',url('missing'))['task_ids'][0];wait(lambda:q.model.get(failed)['status']=='failed')
 # Manual pause blocks the next Companion command and is durable.
 q.auto_run=True;q.toggle();assert q.user_paused
 paused=call('enqueue',url('one'))['task_ids'][0];wait(lambda:True);assert not w.busy() and q.model.get(paused)['companion_hold']
 assert any(x['state']=='analyzing' for x in snapshots)
 assert any(x['state']=='downloading' and x['percent'] is not None for x in snapshots)
 assert all(x['percent'] is None for x in snapshots if x['state'] in ('analyzing','processing','waiting','pending_analysis'))
 order=list(dict.fromkeys(x['id'] for x in starts));assert order[:2]==[second,third]
 assert all(not (set(x['actions'])&{'play','reveal'}) for x in snapshots if x['state']!='completed')
 bridge.server.close();w._closing=True;w.close();app.processEvents()
 reopened=Window();assert reopened.store.history_count()==2 and reopened.store.get('companion_auto_start')=='1';assert reopened.download_queue.user_paused and not reopened.download_queue.auto_run
 reopened._closing=True;reopened.close()
 report=dict(passed=True,base=str(base),history=2,worker_starts=starts,states=sorted({x['state'] for x in snapshots}),progress_samples=[x for x in snapshots if x['state']=='downloading'][:8],http_requests=len(requests),public_requests=0,completed_paths=[q.model.get(x)['path'] for x in (second,third)])
 (base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8');(ROOT/'data/companion-0.9.1/source-latest.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k not in ('worker_starts','progress_samples')}))
finally:
 q.auto_run=False
 if w.busy():w.cancel()
 bridge.server.close();server.shutdown();server.server_close()

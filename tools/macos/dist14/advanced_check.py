from pathlib import Path
import os,sys,json,time,uuid,threading,http.server,functools,traceback
from types import SimpleNamespace
R=Path('/Users/castellen/Developer/Horizonte-Downloader');S=Path(sys._MEIPASS);B=R/'logs/dist14/advanced';B.mkdir(exist_ok=True)
os.environ.update(DOWNLOADER_DATA=str(B/'state'),PYTHONDONTWRITEBYTECODE='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1')
sys.path.insert(0,str(S))
from PySide6.QtWidgets import QApplication
from app.ui import Window,STYLE
from app.companion_bridge import CompanionServer
from companion.protocol import validate
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(R/'logs/macos-v1-tests/fixtures')));threading.Thread(target=server.serve_forever,daemon=True).start()
a=QApplication([]);a.setStyle('Fusion');a.setStyleSheet(STYLE);w=Window();w.show();p=w.transcription_page;p.destination.setText(str(B/'exports'));p.language.setCurrentIndex(p.language.findData('pt'));bridge=SimpleNamespace(window=w,connections=0)
report={'cases':[]};all_events=[];p.companionEvent.connect(lambda identity,event:all_events.append((identity,event)))
try:
 for advanced in [False,True]:
  p.device.setCurrentIndex(p.device.findData('mlx' if advanced else 'cpu'));selection=p.device.currentData()
  request=validate(dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command='transcribe',url=f'http://127.0.0.1:{server.server_port}/two.wav',speakers=advanced,timecodes=advanced))
  before=time.monotonic();reply=CompanionServer.handle(bridge,request);assert reply['ok'],reply
  taskid=reply['task_id'];deadline=time.monotonic()+240
  while p.busy() and time.monotonic()<deadline:a.processEvents();time.sleep(.01)
  assert not p.busy(),'timeout'
  a.processEvents();manager=w.companion_transcriptions;task=manager.tasks[taskid]
  events=[e for identity,e in all_events if identity==taskid];(B/(taskid+'-events.json')).write_text(json.dumps(events,ensure_ascii=False,indent=2));(B/(taskid+'-ui.log')).write_text(p.log.toPlainText())
  assert task['job']['device']=='auto',task['job'];assert p.device.currentData()==selection
  assert task['state']=='completed',task
  complete=next(e for e in events if e['event']=='complete');expected='cpu' if advanced else 'mlx';assert complete['device']==expected,complete
  assert all(Path(x).is_file() for x in task['paths']);assert {'.txt','.srt'}.issubset({Path(x).suffix for x in task['paths']})
  report['cases'].append(dict(advanced=advanced,id=taskid,request_device='auto',ui_selection_preserved=selection,effective_device=complete['device'],seconds=round(time.monotonic()-before,2),paths=task['paths'],receipt=reply,state=task['state']))
 report['ok']=True
except Exception:report.update(ok=False,error=traceback.format_exc());print(report['error'],flush=True)
finally:
 if p.busy():
  p.cancel();deadline=time.monotonic()+15
  while p.busy() and time.monotonic()<deadline:a.processEvents();time.sleep(.03)
 server.shutdown();server.server_close();w.download_queue.auto_run=False;w._closing=True;w.close();w.thumbnails.close();a.processEvents()
 (B/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
sys.exit(0 if report.get('ok') else 1)

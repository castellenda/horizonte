from pathlib import Path
import os,sys,json,time,uuid,threading,http.server,functools,traceback
from types import SimpleNamespace
R=Path('/Users/castellen/Developer/Horizonte-Downloader');S=Path(sys._MEIPASS);B=R/'logs/macos-v1-tests/advanced-offline-2';B.mkdir(exist_ok=True)
os.environ.update(DOWNLOADER_DATA=str(B/'state'),PYTHONDONTWRITEBYTECODE='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1')
sys.path.insert(0,str(S))
from PySide6.QtWidgets import QApplication
from app.ui import Window,STYLE
from app.companion_bridge import CompanionServer
from companion.protocol import validate
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(B.parent/'fixtures')));threading.Thread(target=server.serve_forever,daemon=True).start()
a=QApplication([]);a.setStyle('Fusion');a.setStyleSheet(STYLE);w=Window();w.show();p=w.transcription_page;p.destination.setText(str(B/'exports'));p.language.setCurrentIndex(p.language.findData('pt'));bridge=SimpleNamespace(window=w,connections=0)
report={'cases':[]};all_events=[];p.companionEvent.connect(lambda identity,event:all_events.append((identity,event)))
try:
 for advanced in [True]:
  p.device.setCurrentIndex(p.device.findData('mlx' if advanced else 'cpu'));selection=p.device.currentData()
  taskid=uuid.uuid4().hex;before=time.monotonic();reply={'test':'local-offline'}
  p.start(job=dict(id=taskid,action='transcribe',device='auto',source='local',file=str(B.parent/'fixtures/two.wav'),language='pt',output='both',destination=str(B/'exports'),advanced=True,advanced_options=dict(speakers=True,timecodes=True,speakers_expected=0,start=0,end=None)))
  deadline=time.monotonic()+240
  while p.busy() and time.monotonic()<deadline:a.processEvents();time.sleep(.01)
  assert not p.busy(),'timeout'
  a.processEvents()
  events=[e for identity,e in all_events if identity==taskid];(B/(taskid+'-events.json')).write_text(json.dumps(events,ensure_ascii=False,indent=2));(B/(taskid+'-ui.log')).write_text(p.log.toPlainText())
  assert p.device.currentData()==selection
  complete=next(e for e in events if e['event']=='complete');expected='cpu' if advanced else 'mlx';assert complete['device']==expected,complete
  assert all(Path(x).is_file() for x in complete['paths']);assert {'.txt','.srt'}.issubset({Path(x).suffix for x in complete['paths']})
  report['cases'].append(dict(advanced=advanced,id=taskid,request_device='auto',ui_selection_preserved=selection,effective_device=complete['device'],seconds=round(time.monotonic()-before,2),paths=complete['paths'],receipt=reply,state='completed'))
 report['ok']=True
except Exception:report.update(ok=False,error=traceback.format_exc());print(report['error'],flush=True)
finally:
 if p.busy():
  p.cancel();deadline=time.monotonic()+15
  while p.busy() and time.monotonic()<deadline:a.processEvents();time.sleep(.03)
 server.shutdown();server.server_close();p.review_player.close_player();w.download_queue.auto_run=False;w._closing=True;w.close();w.thumbnails.close();a.processEvents()
 (B/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
sys.exit(0 if report.get('ok') else 1)

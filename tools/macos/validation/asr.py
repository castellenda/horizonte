from pathlib import Path
import os,sys,time,json,uuid,subprocess,traceback
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import threading,functools
R=Path('/Users/castellen/Developer/Horizonte-Downloader');S=Path(sys._MEIPASS);B=R/'logs/macos-v1-tests/asr2';B.mkdir(exist_ok=True)
os.environ.update(DOWNLOADER_DATA=str(B/'state'),PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1')
sys.path.insert(0,str(S))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from app.ui import Window,STYLE
from app.transcription import task_directory
a=QApplication([]);a.setStyle('Fusion');a.setStyleSheet(STYLE);w=Window();w.show();w.navigate('transcribe');p=w.transcription_page;events=[]
p.companionEvent.connect(lambda identifier,event:events.append(event));beats=[0];timer=QTimer();timer.setInterval(20);timer.timeout.connect(lambda:beats.__setitem__(0,beats[0]+1));timer.start()
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
serve=R/'logs/macos-v1-tests/fixtures';server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(serve)));threading.Thread(target=server.serve_forever,daemon=True).start()
report={'cases':[]}
def wait(predicate,seconds=180):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  a.processEvents()
  if predicate():return
  time.sleep(.01)
 raise TimeoutError('Real transcription condition timed out')
def job(device='mlx',source='local',language='pt',file=None):
 value=dict(id=uuid.uuid4().hex,action='transcribe',device=device,source=source,language=language,output='both',destination=str(B/'exports'))
 if source=='local':value['file']=str(file or B.parent/'fixtures/two.wav')
 else:value['url']=f'http://127.0.0.1:{server.server_port}/master.m3u8'
 return value
def execute(value,expected=None,error=False):
 events.clear();before=beats[0];started=time.monotonic();p.start(job=value);assert p.busy();wait(lambda:not p.busy())
 (B/(value['id']+'-log.txt')).write_text(p.log.toPlainText())
 complete=next((e for e in events if e.get('event')=='complete'),None)
 devices=[e['device'] for e in events if e.get('event')=='device']
 if error:
  errors=[e for e in events if e.get('event')=='error'];assert errors and not complete and 'cpu' not in devices
  report['cases'].append(dict(mode=value['device'],expected_failure=True,devices=devices,error=errors[-1]['message']));return
 assert complete,p.log.toPlainText()
 assert complete['device']==expected,(complete,devices)
 assert sum(e.get('event')=='complete' for e in events)==1
 assert len(complete['paths'])==2 and {Path(x).suffix for x in complete['paths']}=={'.txt','.srt'}
 checkpoint=json.loads((task_directory(value['id'])/'checkpoint.json').read_text());segments=checkpoint['segments'];assert segments
 assert all(0<=s['start']<=s['end']<=checkpoint['duration']+.1 for s in segments)
 assert beats[0]-before>5
 report['cases'].append(dict(mode=value['device'],source=value['source'],requested_language=value['language'],detected_language=checkpoint.get('language'),device=expected,seconds=time.monotonic()-started,segments=len(segments),blocks=len(checkpoint['blocks']),device_events=devices,ui_heartbeats=beats[0]-before,paths=complete['paths']))
try:
 execute(job('cpu'),expected='cpu')
 execute(job('mlx'),expected='mlx')
 execute(job('auto','url',None),expected='mlx');assert report['cases'][-1]['detected_language']=='pt'
 long=B/'português-longo-360s.wav'
 if not long.exists():subprocess.run([str(S/'bin/ffmpeg'),'-v','error','-stream_loop','8','-i',str(B.parent/'fixtures/two.wav'),'-t','360','-ac','1','-ar','16000','-c:a','pcm_s16le',str(long)],check=True)
 execute(job('mlx',file=long),expected='mlx');assert report['cases'][-1]['blocks']==2 and report['cases'][-1]['device_events']==['mlx']
 value=job('mlx',file=long);events.clear();p.start(job=value)
 wait(lambda:any(e.get('event')=='stage' and e.get('message','').startswith('Transcrevendo bloco') for e in events))
 worker=int(p.process.processId());query=subprocess.run(['/usr/bin/pgrep','-P',str(worker)],capture_output=True,text=True);children=[int(x) for x in query.stdout.split()]
 assert children,'MLX helper not running'
 end=time.monotonic()+.3
 while time.monotonic()<end:a.processEvents();time.sleep(.01)
 started=time.monotonic();p.cancel();wait(lambda:not p.busy(),15)
 assert p.cancelled and not any(e.get('event')=='complete' for e in events)
 assert not (task_directory(value['id'])/'done').exists()
 for pid in children:
  query=subprocess.run(['/bin/ps','-p',str(pid),'-o','pid='],capture_output=True,text=True);assert query.returncode!=0,('orphan helper',pid)
 report['gpu_cancellation']={'ok':True,'seconds':time.monotonic()-started,'helpers_terminated':children}
 # Explicit MLX is rejected for incompatible advanced options; Automatic keeps CPU available.
 p.device.setCurrentIndex(p.device.findData('mlx'));p.identify_speakers.setChecked(True);p.start()
 assert not p.busy() and 'CPU' in p.status.text()
 p.identify_speakers.setChecked(False);report['advanced_explicit_mlx_guard']='PASS';report['ok']=True
except Exception:report['ok']=False;report['error']=traceback.format_exc();print(report['error'],flush=True)
finally:
 os.environ.pop('HORIZONTE_MLX_MODEL',None)
 if p.busy():
  p.cancel()
  try:wait(lambda:not p.busy(),15)
  except Exception:pass
 timer.stop();w.download_queue.auto_run=False;w._closing=True;w.close();a.processEvents();w.thumbnails.close();server.shutdown();server.server_close()
 (B/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
sys.exit(0 if report.get('ok') else 1)

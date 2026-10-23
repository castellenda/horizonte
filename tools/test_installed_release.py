"""Installed-Setup-only integration harness; never registers/replaces a host."""
import os,sys,json,uuid,time,struct,subprocess,sqlite3,http.server,threading,hashlib
from pathlib import Path
import psutil
R=Path(__file__).resolve().parents[1];I=R.parent/'Builds-e-Instaladores/Teste-RC4';O=R/'data/rc4-installed-tests';O.mkdir(exist_ok=True)
STATE=Path(os.environ['LOCALAPPDATA'])/'Horizonte Downloader 1.0'
assert not STATE.exists() or any((STATE/n).is_file() for n in ('.rc2-test-owned','.rc3-test-owned','.rc4-test-owned')),'Existing V1 user data must not be touched'
STATE.mkdir(exist_ok=True);(STATE/'.rc4-test-owned').touch()
EXE=I/'HorizonteDownloader-1.0.0.4.exe';HOST=I/'companion/HorizonteCompanionHost.exe'
assert EXE.is_file(),'Run the actual Setup before this harness'
TMP=STATE/'temporary';TMP.mkdir(exist_ok=True)
env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_TOKEN='',HUGGING_FACE_HUB_TOKEN='',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4',TEMP=str(TMP),TMP=str(TMP),PATH=os.environ['SystemRoot']+';'+os.environ['SystemRoot']+'\\System32')
for k in ('PYTHONPATH','PYTHONHOME','DOWNLOADER_DATA','SSL_CERT_FILE','REQUESTS_CA_BUNDLE','CURL_CA_BUNDLE','NODE_EXTRA_CA_CERTS'):env.pop(k,None)
root=O/'media';root.mkdir(exist_ok=True)
import shutil
for name in ('video.mp4','two.wav'):shutil.copy2(R.parent/'Relatorios/Testes/fixtures'/name,root/name)
subprocess.run([str(I/'advanced-runtime/bin/ffmpeg.exe'),'-nostdin','-y','-v','error','-i',str(root/'video.mp4'),'-c','copy','-hls_time','2','-hls_list_size','0',str(root/'stream.m3u8')],check=True,creationflags=0x8000000)
(root/'master.m3u8').write_text('#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=500000,RESOLUTION=320x180,CODECS="avc1.64000c,mp4a.40.2"\nstream.m3u8\n')
class Handler(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*a,**k):super().__init__(*a,directory=str(root),**k)
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();url='http://127.0.0.1:'+str(server.server_port)
report=dict(passed=False,installed=str(I),production_registry_modified=False,cases=[],process_modules=[])
def host(command,**data):
 req=dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command,**data);b=json.dumps(req).encode()
 p=subprocess.run([str(HOST),'chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/'],input=struct.pack('<I',len(b))+b,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=I,env=env,timeout=30,creationflags=0x8000000)
 assert len(p.stdout)>=4,(p.returncode,p.stderr);n=struct.unpack('<I',p.stdout[:4])[0];return json.loads(p.stdout[4:4+n])
def settings(**values):
 db=sqlite3.connect(STATE/'downloads.sqlite3');db.execute('CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
 for k,v in values.items():db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',(k,str(v)))
 db.commit();db.close()
def wait(f,seconds=240):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  result=f()
  if result:return result
  time.sleep(.2)
 raise TimeoutError('installed integration')
def complete(task,transcription=False):
 value=host('transcript_status' if transcription else 'status',task_id=task)
 t=value.get('task',{})
 if t.get('state') in ('completed','failed','cancelled'):return value
 return None
def module_snapshot(pid):
 paths=[]
 for p in [psutil.Process(pid)]+psutil.Process(pid).children(recursive=True):
  try:
   if str(I).lower() not in p.exe().lower():continue
   modules=[m.path for m in p.memory_maps() if m.path]
   bad=[s for s in modules if str(R).lower() in s.lower() or '\\.codex\\' in s.lower()]
   assert not bad,bad
   paths.append(dict(pid=p.pid,executable=p.exe(),modules=modules))
  except psutil.NoSuchProcess:pass
 report['process_modules']+=paths
 return paths
def stop_idle():
 # Only the new installed app; never touch a developer process or active work.
 value=host('ping');assert value.get('pending')==0
 p=psutil.Process(value['pid']);assert Path(p.exe()).resolve()==EXE.resolve()
 wait(lambda:not [c for c in p.children(recursive=True) if c.is_running()],15)
 p.terminate();p.wait(15)
try:
 settings(destination=O/'downloads',transcription_destination=O/'exports',transcription_language='pt',transcription_device='auto')
 report['cold']=host('ping');assert report['cold']['code']=='APP_CLOSED',report['cold']
 first=host('enqueue',url=url+'/video.mp4',format='mp4',download_type='video');assert first['ok'],first
 task=first['task_ids'][0];wait(lambda:complete(task));assert complete(task)['task']['state']=='completed'
 ping=host('ping');report['pid']=ping['pid'];assert ping['app_version']=='1.0.0-rc4';module_snapshot(ping['pid'])
 report['cases'].append(dict(name='cold_native_host_download',result=complete(task)))
 for fmt in ('mkv','mp3','m4a'):
  result=host('enqueue',url=url+('/master.m3u8' if fmt in ('mp3','m4a') else '/video.mp4?format='+fmt),format=fmt,download_type='video');assert result['ok'],result
  done=wait(lambda:complete(result['task_ids'][0]));assert done['task']['state']=='completed',done
  report['cases'].append(dict(name='format-'+fmt,result=done))
 # Protect an existing completed file: same source, same format, same destination.
 db=sqlite3.connect(STATE/'downloads.sqlite3');path=Path(db.execute('SELECT path FROM history WHERE path LIKE ? ORDER BY rowid DESC LIMIT 1',('%.mp4',)).fetchone()[0]);db.close()
 before=hashlib.sha256(path.read_bytes()).hexdigest();again=host('enqueue',url=url+'/video.mp4',format='mp4',download_type='video');assert again['ok']
 done=wait(lambda:complete(again['task_ids'][0]));assert done['task']['state']=='completed',done
 assert hashlib.sha256(path.read_bytes()).hexdigest()==before;report['same_name_preserved']=str(path)
 for label,advanced in [('simple-gpu',False),('advanced-gpu',True)]:
  result=host('transcribe',url=url+'/two.wav',speakers=advanced,timecodes=advanced);assert result['ok'],result
  time.sleep(2);module_snapshot(ping['pid']);done=wait(lambda:complete(result['task_id'],True),300);assert done['task']['state']=='completed',done
  project=json.loads((STATE/'transcription/projects'/result['task_id']/'project.json').read_text(encoding='utf-8'))
  doc=project['document'];details=dict(name=label,task_id=result['task_id'],segments=len(doc['segments']),words=sum(len(s.get('words',[])) for s in doc['segments']),speakers=len(doc['speakers']))
  if advanced:
   assert details['speakers']>=2 and details['words']>0
   actual=json.loads((STATE/'transcription/tasks'/result['task_id']/'advanced-complete.json').read_text(encoding='utf-8'));assert actual['device']=='cuda',actual
   details['device']=actual['device']
  report['cases'].append(details)
 stop_idle();env['CUDA_VISIBLE_DEVICES']='-1'
 for label,advanced in [('simple-cpu-fallback',False),('advanced-cpu-fallback',True)]:
  result=host('transcribe',url=url+'/two.wav',speakers=advanced,timecodes=advanced);assert result['ok'],result
  done=wait(lambda:complete(result['task_id'],True),360);assert done['task']['state']=='completed',done
  task=STATE/'transcription/tasks'/result['task_id'];donefile=json.loads((task/'advanced-complete.json').read_text(encoding='utf-8')) if advanced else json.loads((task/'checkpoint.json').read_text(encoding='utf-8')) if (task/'checkpoint.json').exists() else None
  if advanced:assert donefile['device']=='cpu',donefile
  report['cases'].append(dict(name=label,task_id=result['task_id'],result=done,worker_done=donefile))
 module_snapshot(host('ping')['pid']);stop_idle()
 report['passed']=True
except Exception:
 import traceback;report['error']=traceback.format_exc()
finally:
 server.shutdown();(O/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='process_modules'},ensure_ascii=True))
raise SystemExit(not report['passed'])

"""Installed RC6, private data/stdio namespace only; RC5 registry remains unchanged."""
import os,sys,json,uuid,time,struct,sqlite3,threading,http.server,subprocess,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];I=R.parent/'Builds-e-Instaladores/Teste-RC6';O=R/'data/rc6-installed-tests';O.mkdir(exist_ok=True);STATE=I/'qa-state';STATE.mkdir(exist_ok=True)
EXE=I/'HorizonteDownloader-1.0.0.6.exe';HOST=I/'companion/HorizonteCompanionHost.exe';ORIGIN='chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/'
assert EXE.is_file();original_config=(I/'companion/host_config.json').read_text();(O/'production-host-config-preserved.json').write_text(original_config)
(I/'companion/host_config.json').write_text(json.dumps(dict(application='../HorizonteDownloader-1.0.0.6.exe',qa=True,qa_host='com.horizonte.downloader.qa100006')),encoding='utf-8')
# Only this disposable installed copy receives the private data namespace.
def settings(**values):
 db=sqlite3.connect(STATE/'downloads.sqlite3');db.execute('CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
 for k,v in values.items():db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',(k,str(v)))
 db.commit();db.close()
settings(destination=O/'downloads',transcription_destination=O/'exports',companion_auto_start='0',transcription_language='pt',transcription_device='auto')
def host(command,**data):
 req=dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command,**data);b=json.dumps(req).encode();p=subprocess.run([str(HOST),ORIGIN],input=struct.pack('<I',len(b))+b,capture_output=True,cwd=I,timeout=35,creationflags=0x8000000)
 assert len(p.stdout)>=4,(p.returncode,p.stderr);return json.loads(p.stdout[4:4+struct.unpack('<I',p.stdout[:4])[0]])
def wait(f,seconds=180):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  x=f()
  if x:return x
  time.sleep(.2)
 raise TimeoutError('RC6 installed test')
def done(identifier,transcription=False):
 x=host('transcript_status' if transcription else 'status',task_id=identifier)
 return x if x.get('task',{}).get('state') in ('completed','failed','cancelled') else None
report=dict(passed=False,installed=str(I),private_namespace=True,registry_changed=False,queued_scopes=[],downloads=[],collections=[])
root=O/'hls';root.mkdir(exist_ok=True);server=None
try:
 for height,width in [(360,640),(720,1280),(1080,1920)]:
  output=root/f'level-{height}.m3u8'
  subprocess.run([str(I/'advanced-runtime/bin/ffmpeg.exe'),'-nostdin','-v','error','-n','-f','lavfi','-i',f'testsrc2=size={width}x{height}:rate=12','-f','lavfi','-i','sine=frequency=440:sample_rate=44100','-t','3','-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-c:a','aac','-b:a','64k','-hls_time','1','-hls_list_size','0',str(output)],check=True,creationflags=0x8000000)
 master='#EXTM3U\n'+''.join(f'#EXT-X-STREAM-INF:BANDWIDTH={height*2500},RESOLUTION={width}x{height},CODECS="avc1.42c028,mp4a.40.2"\nlevel-{height}.m3u8\n' for height,width in [(360,640),(720,1280),(1080,1920)])
 master=master.replace('\\n','\n')
 for height in (None,2160,1440,1080,720,480,360):(root/f'cap-{height or "best"}.m3u8').write_text(master)
 for name in ('collection-a','collection-b'):(root/(name+'.m3u8')).write_text(master)
 shutil.copy2(R.parent/'Relatorios/Testes/fixtures/two.wav',root/'two.wav')
 class Handler(http.server.SimpleHTTPRequestHandler):
  def __init__(self,*a,**k):super().__init__(*a,directory=str(root),**k)
  def log_message(self,*a):pass
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();url='http://127.0.0.1:'+str(server.server_port)
 report['cold']=host('ping');assert report['cold']['code']=='APP_CLOSED'
 for scope,source in [('video','https://www.youtube.com/watch?v=abcdefghijk'),('playlist','https://www.youtube.com/playlist?list=PL123'),('mix','https://www.youtube.com/watch?v=abcdefghijk&list=RDabcdefghijk')]:
  for height in (None,2160,1440,1080,720,480,360):
   result=host('enqueue',url=source,format='mp4',download_type=scope,height=height,**({'mix_limit':10} if scope=='mix' else {}));assert result['ok'],result
   task=result['task_ids'][0];state=json.loads((STATE/'multi-downloads.json').read_text(encoding='utf-8'));item=next(x for x in state['items'] if x['id']==task);assert item['job']['height']==height and item['job']['scope']==scope,item
   assert host('cancel',task_id=task)['ok'];report['queued_scopes'].append(dict(scope=scope,height=height,task_id=task,persisted=True,cancelled_without_network=True))
 settings(companion_auto_start='1')
 for height in (None,2160,1440,1080,720,480,360):
  result=host('enqueue',url=url+f'/cap-{height or "best"}.m3u8',format='mp4',download_type='video',height=height);assert result['ok'],result
  finished=wait(lambda:done(result['task_ids'][0]));assert finished['task']['state']=='completed',finished
  expected=1080 if height is None or height>=1080 else 720 if height>=720 else 360;actual=finished['task']['resolution'];assert actual==expected,(height,actual,finished)
  report['downloads'].append(dict(requested=height,actual=actual,task_id=result['task_ids'][0],passed=True))
 # Existing collection worker/planner, two controlled real streams; no public Mix downloads.
 playlist=dict(id='controlled',title='RC6 controlled collection',url=url+'/collection-a.m3u8',count=2,items=[dict(index=n,id=f'controlled-{n}',title=f'Item {n}',url=url+'/'+name+'.m3u8',available=True,entry_index=None,reason='') for n,name in [(1,'collection-a'),(2,'collection-b')]])
 job=dict(action='playlist_download',playlist=playlist,selected=[1,2],policy=dict(kind='video',container='mp4',height=720),destination=str(O/'collections'));path=O/'collection-job.json';path.write_text(json.dumps(job))
 env=dict(os.environ,DOWNLOADER_DATA=str(STATE),PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
 p=subprocess.run([str(EXE),'--worker',str(path)],cwd=I,env=env,capture_output=True,timeout=180);(O/'collection-worker.log').write_bytes(p.stdout+p.stderr);events=[json.loads(line) for line in p.stdout.splitlines() if line.startswith(b'{')];complete=next((e for e in events if e.get('event')=='queue_complete'),None);assert p.returncode==0 and complete and complete['verified']==2,events[-3:]
 manifest=json.loads(Path(complete['manifest']).read_text());assert all(item['actual_height']==720 and item['result']['verification']['height']==720 for item in manifest['items']);report['collections'].append(dict(passed=True,items=2,actual_heights=[item['actual_height'] for item in manifest['items']],engine='existing playlist_queue/select_playlist_format'))
 # Audio must ignore the video selection, and transcription remains independent.
 for fmt in ('mp3','m4a'):
  result=host('enqueue',url=url+'/cap-best.m3u8?audio='+fmt,format=fmt,download_type='video',height=None);assert result['ok'];finished=wait(lambda:done(result['task_ids'][0]));assert finished['task']['state']=='completed',finished;report['downloads'].append(dict(format=fmt,task_id=result['task_ids'][0],passed=True))
 transcript=host('transcribe',url=url+'/two.wav',speakers=False,timecodes=False);assert transcript['ok'];finished=wait(lambda:done(transcript['task_id'],True),360);assert finished['task']['state']=='completed',finished;report['transcription_preserved']=True
 report['ping']=host('ping');assert report['ping']['app_version']=='1.0.0-rc6';report['passed']=True
except Exception:
 import traceback;report['error']=traceback.format_exc()
finally:
 if server:server.shutdown()
 (O/'resolution-integration.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=True))
raise SystemExit(not report['passed'])

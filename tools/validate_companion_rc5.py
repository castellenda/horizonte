"""Actual Setup/installed host checks; no browser or UI automation."""
import os,sys,json,subprocess,winreg,hashlib,struct,uuid,time,http.server,threading,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'data/rc5-validation';O.mkdir(exist_ok=True)
I=Path(os.environ['LOCALAPPDATA'])/'Programs/Horizonte Downloader 1.0 RC5';HOST=I/'companion/HorizonteCompanionHost.exe';EXE=I/'HorizonteDownloader-1.0.0.5.exe';NAME='com.horizonte.downloader';ORIGIN='chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/'
PREFIXES=('Software\\Google\\Chrome','Software\\BraveSoftware\\Brave-Browser','Software\\Microsoft\\Edge')
def snapshot():
 rows={}
 for label,hive in [('HKCU',winreg.HKEY_CURRENT_USER),('HKLM',winreg.HKEY_LOCAL_MACHINE)]:
  for prefix in PREFIXES:
   for view in (256,512):
    try:
     with winreg.OpenKey(hive,prefix+'\\NativeMessagingHosts',0,winreg.KEY_READ|view) as k:
      for n in range(winreg.QueryInfoKey(k)[0]):
       name=winreg.EnumKey(k,n)
       with winreg.OpenKey(k,name) as sub:value,kind=winreg.QueryValueEx(sub,'')
       rows['|'.join([label,prefix,str(view),name])]=dict(value=value,kind=kind)
    except FileNotFoundError:pass
 return rows
def prodkey(k):return k.startswith('HKCU|') and k.endswith('|'+NAME)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):(O/(name+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def cli(flag):
 p=subprocess.run([str(HOST),flag],capture_output=True,timeout=45,cwd=I);assert p.returncode==0,(p.returncode,p.stderr);return json.loads(p.stdout)
def host(command,**extras):
 b=json.dumps(dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command,**extras)).encode();p=subprocess.run([str(HOST),ORIGIN],input=struct.pack('<I',len(b))+b,capture_output=True,timeout=35,cwd=I)
 assert len(p.stdout)>=4,(p.returncode,p.stderr);size=struct.unpack('<I',p.stdout[:4])[0];return json.loads(p.stdout[4:4+size])
def wait(f,seconds=300):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  v=f()
  if v:return v
  time.sleep(.3)
 raise TimeoutError('Installed integration')
def identity():
 sys.path.insert(0,str(R));from app.installation import configure_environment;configure_environment(I)
 from companion.windows import exchange
 return exchange(dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command='ping'))
def done(task,transcription=False):
 v=host('transcript_status' if transcription else 'status',task_id=task)
 return v if v.get('task',{}).get('state') in ('completed','failed','cancelled') else None
def stop_test_app():
 import psutil
 p=host('ping')
 if p['code']=='APP_CLOSED':return
 assert p['pending']==0
 process=psutil.Process(p['pid']);assert Path(process.exe()).resolve()==EXE.resolve();assert not process.children(recursive=True)
 state=Path(os.environ['LOCALAPPDATA'])/'Horizonte Downloader 1.0/companion-transcriptions.json'
 if state.is_file():assert not any(t['state'] in ('starting','processing') for t in json.loads(state.read_text(encoding='utf-8'))['tasks'].values())
 process.terminate();process.wait(20)
def verify_registration():
 m=I/'companion'/ (NAME+'.json');d=json.loads(m.read_text(encoding='utf-8'));assert d['name']==NAME and d['type']=='stdio' and ORIGIN in d['allowed_origins'];assert Path(d['path']).resolve()==HOST.resolve()
 config=json.loads((I/'companion/host_config.json').read_text());assert (I/'companion'/config['application']).resolve()==EXE.resolve()
 checked=cli('--check-registration');assert all(r['validity']=='valid' and Path(r['previous']['value']).resolve()==m.resolve() for r in checked['registrations'] if r['hive']=='HKCU')
 before=json.loads((O/'before.json').read_text(encoding='utf-8'));after=snapshot();assert {k:v for k,v in before.items() if not prodkey(k)}=={k:v for k,v in after.items() if not prodkey(k)},'Unrelated/QA or HKLM registration changed'
 return dict(manifest=str(m),host=str(HOST),application=str(EXE),id=ORIGIN,other_registrations_preserved=True,views=checked)
mode=sys.argv[1]
if mode=='before':
 assert not I.exists(),'Installation must be new';write('before',snapshot());print(str(I))
elif mode=='registration':write('registration',verify_registration());print('Six HKCU views valid; unrelated and HKLM values preserved')
elif mode=='repair':
 stop_test_app();m=I/'companion'/(NAME+'.json');original=sha(EXE);m.write_text('{deliberately corrupt RC5 test manifest',encoding='utf-8');result=cli('--repair');verify_registration();assert sha(EXE)==original;assert Path(result['backup']).is_file();saved=json.loads(Path(result['backup']).read_text(encoding='utf-8'));assert saved['owned_manifest_before'].startswith('{deliberately corrupt');write('corrupt-repair',dict(passed=True,backup=result['backup'],application_preserved=True));print('Owned corrupted manifest repaired; original state backed up')
elif mode=='clean':
 stop_test_app();result=cli('--unregister');assert not any(prodkey(k) for k in snapshot());write('clean-production-before-reinstall',dict(passed=True,backup=result['backup'],production_values_absent=True,other_QA_values_preserved=True));print('No production registrations; ready for actual Setup reinstall')
elif mode in ('integration','integration-desktop'):
 root=O/'media';root.mkdir(exist_ok=True);unique=uuid.uuid4().hex
 shutil.copy2(R.parent/'Relatorios/Testes/fixtures/video.mp4',root/('RC5-'+unique+'.mp4'));shutil.copy2(R.parent/'Relatorios/Testes/fixtures/two.wav',root/('RC5-'+unique+'.wav'))
 class Handler(http.server.SimpleHTTPRequestHandler):
  def __init__(self,*a,**k):super().__init__(*a,directory=str(root),**k)
  def log_message(self,*a):pass
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();url='http://127.0.0.1:'+str(server.server_port)
 import ctypes
 package_length=ctypes.c_uint32();package_status=ctypes.WinDLL('kernel32').GetCurrentPackageFullName(ctypes.byref(package_length),None)
 report=dict(controller_package_status=package_status,launch_mode=mode,passed=False,installed=str(I),transport='actual installed native host stdio + application named pipe; NOT browser popup')
 try:
  report['cold']=host('ping');assert report['cold']['code']=='APP_CLOSED'
  sent=host('enqueue',url=url+'/RC5-'+unique+'.mp4',format='mp4',download_type='video');assert sent['ok'],sent
  started=identity();assert not started['visible'] and Path(started['application']).resolve()==EXE.resolve();report['cold_hidden']=started
  result=wait(lambda:done(sent['task_ids'][0]));assert result['task']['state']=='completed',result;report['download']=result
  opened=host('activate');assert opened['ok'];visible=identity();assert visible['visible'] and visible['pid']==started['pid'];report['open_connection']=visible
  transcription=host('transcribe',url=url+'/RC5-'+unique+'.wav',speakers=False,timecodes=False);assert transcription['ok'],transcription
  result=wait(lambda:done(transcription['task_id'],True),360);assert result['task']['state']=='completed',result;report['transcription']=result
  assert host('ping')['pid']==started['pid'];report['reconnection_same_instance']=True;report['passed']=True
 except Exception:
  import traceback;report['error']=traceback.format_exc()
 finally:server.shutdown();write(mode,report);print(json.dumps({k:v for k,v in report.items() if k not in ('download','transcription')},ensure_ascii=True))
 assert report['passed'],report.get('error')
elif mode=='stop':stop_test_app();print('Idle RC5 test process stopped; no active work interrupted')

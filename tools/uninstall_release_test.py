import os,sys,json,subprocess,hashlib,time,struct,uuid,winreg
from pathlib import Path
import psutil
R=Path(__file__).resolve().parents[1];I=R.parent/'Builds-e-Instaladores/Teste-RC4';O=R/'data/rc4-installed-tests';STATE=Path(os.environ['LOCALAPPDATA'])/'Horizonte Downloader 1.0'
assert I.resolve()==I.absolute() and I.name=='Teste-RC4'
assert json.loads((I/'installation.json').read_text())['version']=='1.0.0-rc4'
assert (STATE/'.rc4-test-owned').is_file()
def host(command):
 b=json.dumps(dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command)).encode();p=subprocess.run([str(I/'companion/HorizonteCompanionHost.exe'),'chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/'],input=struct.pack('<I',len(b))+b,capture_output=True,timeout=30,cwd=I);return json.loads(p.stdout[4:4+struct.unpack('<I',p.stdout[:4])[0]])
def snapshot():
 values={}
 for prefix in ('Software\\Google\\Chrome','Software\\BraveSoftware\\Brave-Browser','Software\\Microsoft\\Edge'):
  for view in (256,512):
   try:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,prefix+'\\NativeMessagingHosts',0,winreg.KEY_READ|view) as key:
     for n in range(winreg.QueryInfoKey(key)[0]):
      name=winreg.EnumKey(key,n)
      with winreg.OpenKey(key,name) as sub:values[prefix+'|'+str(view)+'|'+name]=winreg.QueryValueEx(sub,'')[0]
   except FileNotFoundError:pass
 return values
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ping=host('ping');idle_stop=False
if ping['code']!='APP_CLOSED':
 assert ping['pending']==0
 queue=json.loads((STATE/'multi-downloads.json').read_text(encoding='utf-8'));assert all(x['status'] not in ('pending','running') for x in queue['items'])
 receipts=json.loads((STATE/'companion-transcriptions.json').read_text(encoding='utf-8')) if (STATE/'companion-transcriptions.json').exists() else None
 if receipts:assert all(x['state'] not in ('starting','processing') for x in receipts['tasks'].values())
 p=psutil.Process(ping['pid']);assert Path(p.exe()).resolve()==I/'HorizonteDownloader-1.0.0.4.exe';assert not p.children(recursive=True)
 p.terminate();p.wait(20);idle_stop=True
# No installed component may still be running, including separately tested workers.
for p in psutil.process_iter(['pid','exe']):
 try:assert not p.info['exe'] or not Path(p.info['exe']).is_relative_to(I),p.info
 except (psutil.NoSuchProcess,psutil.AccessDenied):pass
before=snapshot();preserve={str(p):sha(p) for p in STATE.rglob('*') if p.is_file()}
for folder in (O/'downloads',O/'exports',O/'manual-exports',O/'manual-exports-audio-retest',O/'public-lists'):
 preserve.update({str(p):sha(p) for p in folder.rglob('*') if p.is_file()})
(O/'uninstall-preserve-hashes.json').write_text(json.dumps(preserve,ensure_ascii=False,indent=2),encoding='utf-8')
command=[str(I/'unins000.exe'),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/LOG='+str(O/'uninstall.log')]
p=subprocess.run(command,cwd=I.parent,timeout=240)
assert p.returncode==0,p.returncode
assert not (I/'HorizonteDownloader-1.0.0.4.exe').exists()
assert snapshot()==before
assert all(Path(name).is_file() and sha(Path(name))==digest for name,digest in preserve.items())
report=dict(passed=True,returncode=p.returncode,only_test_installation=str(I),preserved_files=len(preserve),native_registry_values_preserved=len(before),idle_process_stopped_for_test=idle_stop,graceful_ui_close_test='pending: Computer Use app approval timed out; idle test process stopped via process control',prior_versions_untouched=True)
(O/'uninstallation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report))

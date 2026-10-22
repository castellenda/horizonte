"""Real framed host/IPC smoke against the sole QA 0.9.12 process."""
import json,struct,subprocess,time,uuid,sys,os,shutil,winreg
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'data/status-0912/native';OUT.mkdir(parents=True,exist_ok=True)
DIST=ROOT/'dist/HorizonteDownloader-0.9.12';EXE=DIST/'HorizonteDownloader-0.9.12.exe';STATE=DIST/'qa-state'
HOST=DIST/'companion/HorizonteCompanionHost.exe';origin='chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/'
def registry():
 rows={}
 for prefix in ['Software\\Google\\Chrome','Software\\BraveSoftware\\Brave-Browser','Software\\Microsoft\\Edge']:
  for view in [256,512]:
   try:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,prefix+'\\NativeMessagingHosts',0,winreg.KEY_READ|view) as key:
     index=0
     while True:
      try:name=winreg.EnumKey(key,index);index+=1
      except OSError:break
      if name=='com.horizonte.downloader.qa0912':continue
      with winreg.OpenKey(key,name) as sub:rows[prefix+'|'+str(view)+'|'+name]=winreg.QueryValueEx(sub,'')[0]
   except FileNotFoundError:pass
 return rows
before=registry();subprocess.run([sys.executable,'tools/register_companion_qa.py',str(DIST),'--apply','--report',str(OUT/'registration.json')],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
assert registry()==before
(OUT/'previous-registrations.json').write_text(json.dumps(before,indent=2))
shutil.copy2(ROOT/'dist/HorizonteDownloader-0.9.10.3-final/advanced-runtime.json',DIST/'advanced-runtime.json')
def host(command,**data):
 request=dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=command,**data);b=json.dumps(request).encode()
 result=subprocess.run([str(HOST),origin],input=struct.pack('<I',len(b))+b,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
 assert len(result.stdout)>=4,result.stderr
 size=struct.unpack('<I',result.stdout[:4])[0];return json.loads(result.stdout[4:4+size])
def until(f):
 for _ in range(160):
  try:
   value=f()
   if value:return value
  except (OSError,ValueError,KeyError):pass
  time.sleep(.1)
 raise TimeoutError('QA observation timeout')
def observed():return json.loads((STATE/'qa-observed.json').read_text())
def control(**data):
 (STATE/'qa-control.json').write_text(json.dumps(dict(nonce=uuid.uuid4().hex,**data)))
report=dict(passed=False,registry_previous_unchanged=True)
report['cold']=host('ping');assert report['cold']['code']=='APP_CLOSED'
proc=subprocess.Popen([str(EXE),'--background','--qa-observe'],cwd=DIST,creationflags=subprocess.CREATE_NO_WINDOW)
try:
 until(lambda:observed()['pid']==proc.pid)
 report['hidden']=host('ping');assert report['hidden']['app_version']=='0.9.12' and report['hidden']['connected']
 assert not observed()['visible']
 control(restore=True,resize=[1448,1000]);until(lambda:observed()['visible'])
 report['visible']=host('ping');assert report['visible']['connected']
 control(capture='compiled-download.png');until(lambda:(STATE/'compiled-download.png').is_file())
 shutil.copy2(STATE/'compiled-download.png',OUT/'compiled-download.png')
 control(hide=True);until(lambda:not observed()['visible']);report['hidden_again']=host('ping');assert report['hidden_again']['connected']
 # Real browser extension talks to the registered QA host while window is hidden.
 r=subprocess.run([str(ROOT/'bin/node.exe'),'tools/test_format_picker_0912.mjs','--native'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
 (OUT/'browser.log').write_bytes(r.stdout);assert r.returncode==0,r.stdout[-2000:]
 browser=json.loads((ROOT/'data/status-0912/format-native/validation.json').read_text());assert browser['native_ping']['connected'] and browser['native_ping']['app_version']=='0.9.12'
 report['real_extension']=browser['native_ping'];report['final_observed']=observed()
 assert not observed()['tasks'] and not observed()['transcription_active']
 assert registry()==before;report['passed']=True
finally:
 control(exit=True);proc.wait(timeout=20)
 (OUT/'validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))

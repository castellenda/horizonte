from pathlib import Path
import os,sys,json,time,uuid,subprocess,struct
from companion.macos_transport import exchange
R=Path('/Users/castellen/Developer/Horizonte-Downloader');req=lambda cmd:dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=cmd)
r={'finder_reopen':exchange(req('ping'))};assert r['finder_reopen']['visible'] and r['finder_reopen']['main_application'];pid=r['finder_reopen']['pid'];r['second_launch_exit']=subprocess.run([sys.executable,'--background'],timeout=20).returncode;assert r['second_launch_exit']==0;r['single_instance']=exchange(req('ping'))['pid']==pid
shim=Path.home()/'Library/Application Support/Horizonte Downloader/companion/HorizonteCompanionHost'
# Read the registered host path, not the extension's source tree.
manifest=Path.home()/'Library/Application Support/BraveSoftware/Brave-Browser/NativeMessagingHosts/com.horizonte.downloader.json';shim=Path(json.loads(manifest.read_text())['path'])
h=subprocess.Popen([str(shim),"chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def host(command):
 b=json.dumps(req(command)).encode();h.stdin.write(struct.pack('<I',len(b))+b);h.stdin.flush();n=struct.unpack('<I',h.stdout.read(4))[0];return json.loads(h.stdout.read(n))
r['native_host_reconnected']=host('ping');assert r['native_host_reconnected']['connected'];assert r['native_host_reconnected']['pid']==pid;h.stdin.close();h.wait(timeout=10)
# Cold background start in a separate test-only namespace, no real user jobs.
B=R/'logs/macos-v1-tests/background-final';B.mkdir(exist_ok=True);os.environ['DOWNLOADER_DATA']=str(B/'state');env=dict(os.environ);p=subprocess.Popen([sys.executable,'--background'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 deadline=time.monotonic()+20
 while True:
  try:state=exchange(req('ping'),1000);break
  except OSError:
   if time.monotonic()>deadline:raise
   time.sleep(.1)
 r['cold_background']=state;assert state['pid']==p.pid and not state['visible'],state
finally:p.terminate();p.wait(timeout=15)
r['ok']=True;(R/'logs/MACOS_V1_FINAL_LIFECYCLE.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))

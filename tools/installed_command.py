import sys,json,struct,uuid,time,subprocess,os
from pathlib import Path
r=Path(__file__).resolve().parents[1];i=r.parent/'Builds-e-Instaladores/Teste-RC4'
req=dict(v=1,id=uuid.uuid4().hex,created=int(time.time()),command=sys.argv[1])
if len(sys.argv)>2:req['task_id']=sys.argv[2]
b=json.dumps(req).encode();p=subprocess.run([str(i/'companion/HorizonteCompanionHost.exe'),'chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/'],input=struct.pack('<I',len(b))+b,capture_output=True,cwd=i,timeout=30)
n=struct.unpack('<I',p.stdout[:4])[0];result=json.loads(p.stdout[4:4+n]);print(json.dumps(result))

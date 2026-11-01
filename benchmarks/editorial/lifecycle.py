import json,os,signal,subprocess,time
from pathlib import Path
root=Path(__file__).resolve().parent;python=Path.home()/'Developer/Horizonte-Downloader/shared/ai-cuts/runtime/bin/python'
results=[]
for variant in ['ai_cuts','ai_cuts_experiment']:
 cmd=[str(python),'-m',variant,str(root/'corpus/long_synthetic.json'),'--count','3','--max-duration','160']
 p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=dict(os.environ,PYTHONPYCACHEPREFIX=str(root/'cache')))
 while True:
  line=p.stderr.readline()
  if not line:raise AssertionError('Ended before inference')
  if '"event": "window"' in line or '"event": "finder"' in line:break
 p.send_signal(signal.SIGTERM);out,err=p.communicate(timeout=30)
 assert p.returncode==130 and json.loads(out)['status']=='cancelled',(p.returncode,out,err)
 results.append(dict(variant=variant,test='cancel',exit=p.returncode,output=json.loads(out),stderr=err))
 p=subprocess.run(cmd+['--timeout','0.0001'],capture_output=True,text=True,timeout=30)
 assert p.returncode==1 and json.loads(p.stdout)['error']['code']=='TimeoutError',(p.returncode,p.stdout,p.stderr)
 results.append(dict(variant=variant,test='timeout',exit=p.returncode,output=json.loads(p.stdout),stderr=p.stderr))
(root/'results/lifecycle.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
print('Lifecycle original and experimental: cancel + timeout PASS')

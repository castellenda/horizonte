import json,subprocess,sys,time,signal
from pathlib import Path
python='/Users/castellen/Developer/Horizonte-Downloader/shared/ai-cuts/runtime/bin/python'
base=[python,'-m','ai_cuts','work/validation/synthetic.json','--count','1','--max-duration','130']
# Cancel while decoding, after model has loaded.
p=subprocess.Popen(base,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
while True:
 line=p.stderr.readline()
 if not line:raise AssertionError('Process ended before window')
 if '"event": "window"' in line:break
p.send_signal(signal.SIGTERM);out,err=p.communicate(timeout=30)
assert p.returncode==130 and json.loads(out)['status']=='cancelled',(p.returncode,out,err)
Path('work/validation/cancel.json').write_text(json.dumps(dict(exit=p.returncode,result=json.loads(out),stderr=err),indent=2))
# Exercise overlapping windows with real inference using synthetic data only.
rows=json.loads(Path('work/validation/synthetic.json').read_text())
long=[]
for i in range(4):
 for r in rows:long.append(dict(start=r['start']+i*140,end=r['end']+i*140,text=r['text']))
Path('work/validation/windowed.json').write_text(json.dumps(long,ensure_ascii=False))
p=subprocess.run([python,'-m','ai_cuts','work/validation/windowed.json','--window-chars','1600','--count','3','--max-duration','130'],capture_output=True,text=True,timeout=300)
assert p.returncode==0,(p.stdout,p.stderr)
obj=json.loads(p.stdout);assert obj['suggestions'];assert p.stderr.count('"event": "window"')>1
Path('work/validation/windowed-result.json').write_text(json.dumps(dict(result=obj,stderr=p.stderr),ensure_ascii=False,indent=2))
print('Cancellation and real windowed inference passed')

import os,json,subprocess,sys,re,time
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'data/companion-09102/unit-files';out.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,QT_QPA_PLATFORM='offscreen');rows=[]
for p in sorted((root/'tests').glob('test_*.py')):
 start=time.monotonic()
 try:
  r=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p',p.name,'-q'],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
  content=r.stdout.decode('utf-8',errors='replace');match=re.search(r'Ran (\d+) tests?',content)
  row={'file':p.name,'passed':r.returncode==0,'cases':int(match[1]) if match else 0,'elapsed':round(time.monotonic()-start,2),'returncode':r.returncode}
 except subprocess.TimeoutExpired as e:
  content=(e.stdout or b'').decode('utf-8',errors='replace');row={'file':p.name,'passed':False,'timeout':True,'cases':0}
 (out/(p.stem+'.log')).write_text(content,encoding='utf-8');rows.append(row)
 (out/'validation.json').write_text(json.dumps({'passed':all(x['passed'] for x in rows),'files':rows,'cases':sum(x['cases'] for x in rows)},indent=2),encoding='utf-8')
 print(json.dumps(row),flush=True)
raise SystemExit(0 if all(x['passed'] for x in rows) else 1)

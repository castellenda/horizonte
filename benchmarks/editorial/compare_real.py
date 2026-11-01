import json,subprocess,time,sys,os
from pathlib import Path
root=Path(__file__).resolve().parent;results=root.parents[2]/'private-editorial/results';results.mkdir(exist_ok=True)
python=Path.home()/'Developer/Horizonte-Downloader/shared/ai-cuts/runtime/bin/python'
annotations={'real_authorized':dict(count=1,min_duration=15,max_duration=45,window_chars=4000)}
summary=[]
for case,cfg in annotations.items():
 for model in ['light','advanced']:
  for variant in ['original','experimental']:
   stem=f'{case}-{model}-{variant}';out=results/(stem+'.json');log=results/(stem+'.jsonl')
   cmd=[str(python),'-m','benchmarks.editorial.worker',variant,str(root.parents[2]/'private-editorial'/(case+'.json')),'--model',model,'--timeout','900']
   for key in ['count','min_duration','max_duration','window_chars']:cmd.extend(['--'+key.replace('_','-'),str(cfg[key])])
   print('START',stem,flush=True);t=time.monotonic()
   with out.open('w') as stdout,log.open('w') as stderr:
    p=subprocess.Popen(cmd,stdout=stdout,stderr=stderr,env=dict(os.environ,PYTHONPYCACHEPREFIX=str(root/'cache')))
    try:code=p.wait(timeout=1000)
    except subprocess.TimeoutExpired:
     p.terminate()
     try:code=p.wait(timeout=15)
     except subprocess.TimeoutExpired:p.kill();code=p.wait()
   try:obj=json.loads(out.read_text())
   except Exception:obj={}
   events=[]
   for line in log.read_text().splitlines():
    try:events.append(json.loads(line))
    except Exception:pass
   row=dict(case=case,model=model,variant=variant,exit=code,seconds=time.monotonic()-t,status=obj.get('status'),cuts=len(obj.get('suggestions',[])),calls=sum(e.get('event')=='memory' for e in events),windows=sum(e.get('event') in ['window','finder'] for e in events),peak_mlx_bytes=max([e.get('mlx_peak_bytes',0) for e in events]+[0]),peak_rss_bytes=max([e.get('process_peak_rss_bytes',0) for e in events]+[0]))
   summary.append(row);(results/'summary.json').write_text(json.dumps(summary,indent=2));print('END',json.dumps(row),flush=True)

import os,json,subprocess,sys,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
base=ROOT/'data/companion-09103/language';rows=[]
for name,source,language,advanced,expected in [('english-advanced',base/'english.wav',None,True,'português'),('silence-error',base/'inconclusive.wav',None,True,'inconclusiva'),('manual-portuguese',ROOT/'data/diarization-095/fixtures/two.wav','pt',False,None)]:
    job=dict(id=uuid.uuid4().hex,source='local',file=str(source),language=language,advanced_metadata=advanced,device='auto',destination=str(base/'exports'),output='both',action='transcribe')
    target=base/(name+'.job.json');target.write_text(json.dumps(job),encoding='utf-8')
    r=subprocess.run([sys.executable,str(ROOT/'main.py'),'--transcribe-worker',str(target)],cwd=ROOT,env=dict(os.environ,DOWNLOADER_DATA=str(base/'guard-state')),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
    output=r.stdout.decode('utf-8',errors='replace');(base/(name+'.log')).write_text(output,encoding='utf-8');events=[]
    for line in output.splitlines():
        try:events.append(json.loads(line))
        except ValueError:pass
    errors=[e for e in events if e.get('event')=='error'];complete=[e for e in events if e.get('event')=='complete']
    if expected:
        assert r.returncode and errors and expected in errors[-1]['message'],(name,r.returncode,output[-700:]);assert not complete
    else:assert r.returncode==0 and complete,(name,r.returncode,output[-700:])
    rows.append(dict(name=name,passed=True,code=r.returncode,error=errors[-1]['message'] if errors else None,complete=bool(complete)))
    print(rows[-1],flush=True)
(base/'guard-validation.json').write_text(json.dumps(dict(passed=True,cases=rows),indent=2),encoding='utf-8')

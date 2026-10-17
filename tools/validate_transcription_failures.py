"""Real worker error handling against invalid and unavailable HTTP URLs."""
import json,os,subprocess,sys,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
base=ROOT/'data/transcription-failures';base.mkdir(parents=True,exist_ok=True)
exe=ROOT/'dist/HorizonteDownloader-0.6/HorizonteDownloader-0.6.exe'
reports=[]
for label,url in [('invalid','file:///not-a-web-video'),('network','http://127.0.0.1:1/unavailable.wav')]:
    identifier=uuid.uuid4().hex;state=base/label
    job=dict(id=identifier,action='transcribe',url=url,language='pt',device='cpu',output='both',destination=str(base/'exports'))
    path=base/(label+'.json');path.write_text(json.dumps(job),encoding='utf-8')
    environment=dict(os.environ,DOWNLOADER_DATA=str(state),PATH=str(Path(os.environ.get('SystemRoot','C:/Windows'))/'System32'))
    started=time.monotonic();process=subprocess.run([str(exe),'--transcribe-worker',str(path)],env=environment,capture_output=True,text=True,encoding='utf-8',timeout=60)
    events=[json.loads(line) for line in process.stdout.splitlines() if line.startswith('{')]
    assert process.returncode!=0 and any(e['event']=='error' for e in events)
    assert not any(e['event']=='complete' for e in events)
    assert not (state/'transcription/tasks'/identifier/'media').exists()
    reports.append(dict(scenario=label,passed=True,seconds=round(time.monotonic()-started,3),error=next(e['message'] for e in events if e['event']=='error'),temporary_media_cleaned=True))
(ROOT/'transcription-failures.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(reports,ensure_ascii=True,indent=2))

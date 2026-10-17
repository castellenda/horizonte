"""One public native-extractor pipeline check, not an accuracy benchmark."""
import json,os,subprocess,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
base=ROOT/'data/transcription-public-final';base.mkdir(parents=True,exist_ok=True)
job=dict(id=uuid.uuid4().hex,action='transcribe',url='https://www.tiktok.com/@brunavisconti/video/7697388470813150516?is_from_webapp=1&sender_device=pc',destination=str(base/'exports'),language=None,device='auto',output='both')
path=base/'job.json';path.write_text(json.dumps(job),encoding='utf-8')
env=dict(os.environ,DOWNLOADER_DATA=str(base/'state'),PATH=str(Path(os.environ.get('SystemRoot','C:/Windows'))/'System32'))
started=time.monotonic();process=subprocess.run([str(ROOT/'dist/HorizonteDownloader-0.6/HorizonteDownloader-0.6.exe'),'--transcribe-worker',str(path)],env=env,capture_output=True,text=True,encoding='utf-8',timeout=150)
events=[json.loads(line) for line in process.stdout.splitlines() if line.startswith('{')]
(base/'events.json').write_text(json.dumps(events,ensure_ascii=False,indent=2),encoding='utf-8')
complete=next((event for event in events if event['event']=='complete'),None)
metadata=next((event for event in events if event['event']=='metadata'),{})
report=dict(compiled=True,url=job['url'],passed=False,formal_accuracy_evaluated=False,seconds=round(time.monotonic()-started,3))
if complete:
    excluded=any(e['event']=='log' and 'musical avulsa' in e.get('message','') for e in events)
    consistent=bool(metadata.get('duration')) and abs(complete['duration']-metadata['duration'])<1.5
    outputs=[Path(path) for path in complete['paths']]
    clean=not (base/'state/transcription/tasks'/job['id']/'media').exists()
    report.update(passed=process.returncode==0 and excluded and consistent and clean and all(p.stat().st_size>0 for p in outputs),bonus_music_excluded=excluded,video_audio_duration_consistent=consistent,metadata_duration=metadata.get('duration'),actual_duration=complete['duration'],temporary_media_cleaned=clean,characters=len(complete['preview']),segments=complete['segments'],exports=complete['paths'])
else:report['error']=next((e['message'] for e in reversed(events) if e['event'] in ('log','error')),process.stderr)
(ROOT/'transcription-public.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))

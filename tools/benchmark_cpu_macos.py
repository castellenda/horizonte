import sys,time,json,os,resource
from pathlib import Path
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
S=Path(__file__).resolve().parents[1];R=S.parents[1];out=R/'logs/rc6-r3-benchmark';out.mkdir(exist_ok=True)
file=S/'tests/fixtures/installed-rc6/two.wav';audio=decode_audio(str(file));duration=len(audio)/16000
started=time.perf_counter();model=WhisperModel(str(S/'models/whisper-turbo'),device='cpu',compute_type='int8',cpu_threads=max(1,min(8,(os.cpu_count() or 2)//2)),num_workers=1,local_files_only=True);load=time.perf_counter()-started
rows=[]
for index in range(3):
 before=resource.getrusage(resource.RUSAGE_SELF);t=time.perf_counter();segments,info=model.transcribe(audio,language='pt',beam_size=5,vad_filter=True,condition_on_previous_text=False)
 segments=[dict(start=s.start,end=s.end,text=s.text) for s in segments];elapsed=time.perf_counter()-t;after=resource.getrusage(resource.RUSAGE_SELF)
 rows.append(dict(run='cold' if index==0 else 'warm-'+str(index),inference_seconds=elapsed,total_seconds=elapsed+(load if index==0 else 0),cpu_process_percent=100*((after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime))/elapsed,peak_rss_bytes=after.ru_maxrss,segments=segments,text=' '.join(s['text'].strip() for s in segments)))
report=dict(backend='faster-whisper 1.2.1 / CTranslate2 4.8.3',model='large-v3-turbo CT2 RC6',precision='int8',cpu_threads=max(1,min(8,(os.cpu_count() or 2)//2)),file=str(file),duration_seconds=duration,load_seconds=load,beam_size=5,vad_filter=True,gpu_utilization=None,energy_joules=None,temperature=None,runs=rows)
(out/'cpu-baseline.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='runs'},indent=2));print([(r['run'],round(r['inference_seconds'],3)) for r in rows])

import sys,time,json,resource,unicodedata,re
from pathlib import Path
S=Path(__file__).resolve().parents[1];R=S.parents[1];sys.path.insert(0,str(S));B=R/'logs/rc6-r3-benchmark'
from app.asr_backends import MLXBackend
from faster_whisper.audio import decode_audio
file=S/'tests/fixtures/installed-rc6/two.wav';audio=decode_audio(str(file));duration=len(audio)/16000
started=time.perf_counter();backend=MLXBackend(lambda:None,B/'mlx');initialization=time.perf_counter()-started
rows=[]
try:
 for index in range(3):
  before=resource.getrusage(resource.RUSAGE_SELF);t=time.perf_counter();segments,info=backend.transcribe(audio,language='pt',beam_size=5,vad_filter=True,condition_on_previous_text=False)
  segments=[dict(start=s.start,end=s.end,text=s.text) for s in segments];elapsed=time.perf_counter()-t;after=resource.getrusage(resource.RUSAGE_SELF);metrics=backend.metrics[-1]
  cpu_parent=(after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime)
  cpu_child=metrics['seconds']*metrics['cpu_process_percent']/100
  rows.append(dict(run='cold' if index==0 else 'warm-'+str(index),inference_seconds=metrics['seconds'],pipeline_seconds=elapsed,total_seconds=elapsed+(initialization if index==0 else 0),cpu_process_percent=100*(cpu_parent+cpu_child)/elapsed,worker_peak_rss_bytes=metrics['peak_rss_bytes'],parent_peak_rss_bytes=after.ru_maxrss,mlx_peak_allocated_bytes=metrics['mlx_peak_allocated_bytes'],segments=segments,text=' '.join(s['text'].strip() for s in segments)))
finally:backend.close()
report=dict(backend='mlx-whisper 0.4.3 / MLX 0.32.4 Metal GPU',model='mlx-community/whisper-large-v3-turbo',revision='a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb',precision='float16',file=str(file),duration_seconds=duration,initialization_seconds=initialization,model_load_seconds=backend.metrics[0]['seconds'],decoding='greedy temperature=0 (MLX 0.4.3 does not implement beam search)',vad='same faster-whisper Silero VAD + original timestamp mapping',gpu_utilization=None,energy_joules=None,temperature=None,runs=rows)
def words(text):return re.findall(r'\w+',unicodedata.normalize('NFC',text).lower())
def wer(reference,text):
 a,b=words(reference),words(text);previous=list(range(len(b)+1))
 for i,x in enumerate(a,1):
  row=[i]
  for j,y in enumerate(b,1):row.append(min(row[-1]+1,previous[j]+1,previous[j-1]+(x!=y)))
  previous=row
 return previous[-1]/max(1,len(a))
reference=' '.join(x['text'] for x in json.loads((S/'tests/fixtures/installed-rc6/two.reference.json').read_text())['turns'])
cpu=json.loads((B/'cpu-baseline.json').read_text())
for row in cpu['runs']:row['synthetic_reference_wer']=wer(reference,row['text'])
for row in rows:row['synthetic_reference_wer']=wer(reference,row['text']);assert all(0<=s['start']<=s['end']<=duration+.1 for s in row['segments'])
(B/'mlx-comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));(B/'cpu-baseline.json').write_text(json.dumps(cpu,ensure_ascii=False,indent=2))
summary=dict(cpu_warm_seconds=sum(x['inference_seconds'] for x in cpu['runs'][1:])/2,mlx_warm_seconds=sum(x['pipeline_seconds'] for x in rows[1:])/2,cpu_wer=cpu['runs'][0]['synthetic_reference_wer'],mlx_wer=rows[0]['synthetic_reference_wer'])
summary['warm_time_reduction_percent']=100*(1-summary['mlx_warm_seconds']/summary['cpu_warm_seconds'])
(B/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2));print([(x['run'],x['pipeline_seconds'],x['worker_peak_rss_bytes']) for x in rows])

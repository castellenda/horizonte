"""Real existing Whisper/VAD with controlled audio; never downloads a model."""
import json,subprocess,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
base=ROOT/'data/companion-09103/language';base.mkdir(parents=True,exist_ok=True)
from app.transcription import configure_runtime,candidate_devices
from app.paths import media_tools
from app.speech_language import detect,consensus
ffmpeg,ffprobe=media_tools()
pt=ROOT/'data/diarization-095/fixtures/two.wav'
def run(args):subprocess.run([ffmpeg,'-nostdin','-v','error','-y',*map(str,args)],check=True)
for kind,source in [('instrumental','aevalsrc=0.10*sin(2*PI*220*t)+0.06*sin(2*PI*330*t)+0.03*sin(2*PI*440*t):s=16000:d=55'),('silence','anullsrc=r=16000:cl=mono:d=55')]:
    run(['-f','lavfi','-i',source,'-i',pt,'-filter_complex','[0:a][1:a]concat=n=2:v=0:a=1[out]','-map','[out]',base/(kind+'.wav')])
run(['-f','lavfi','-i','anullsrc=r=16000:cl=mono:d=15',base/'inconclusive.wav'])
report=dict(passed=False,cases=[],fixtures='Synthesized speech and instrumental/silent intros; not the user YouTube video')
try:
    import ctranslate2
    from faster_whisper import WhisperModel
    device,compute=next(candidate_devices('auto',ctranslate2));model=WhisperModel(str(configure_runtime()),device=device,compute_type=compute,local_files_only=True)
    report.update(device=device,compute=compute)
    for name,path,expected in [('portuguese',pt,'pt'),('instrumental',base/'instrumental.wav','pt'),('silence',base/'silence.wav','pt'),('english',base/'english.wav','en'),('inconclusive',base/'inconclusive.wav',None)]:
        duration=float(subprocess.check_output([ffprobe,'-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(path)]))
        try:
            lang,diag=detect(model,path,duration,base,lambda:None)
            assert lang==expected,(name,lang,diag)
            report['cases'].append(dict(name=name,language=lang,diagnostic=diag))
        except ValueError as exc:
            if expected is not None:raise
            assert 'inconclusiva' in str(exc)
            report['cases'].append(dict(name=name,error=str(exc)))
        (base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(name,report['cases'][-1],flush=True)
    try:consensus([dict(language=l,probability=.99,speech_seconds=10) for l in ('pt','en')])
    except ValueError:report['ambiguous_rejected']=True
    else:raise AssertionError('Mixed evidence accepted')
    report['passed']=True
except Exception:report['error']=traceback.format_exc()
(base/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report));raise SystemExit(not report['passed'])

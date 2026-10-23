"""Offline-only CLI: no desktop imports or personal application state."""
import argparse
import contextlib
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from experiments.diarization095.storage import StageStore,atomic,read,sha
from experiments.diarization095.document import assemble,render_txt


def environment(run):
    cache=ROOT/'data/diarization-095/cache'
    temp=Path(run).parent/'runtime-tmp';temp.mkdir(parents=True,exist_ok=True)
    writable=Path(os.environ.get('DOWNLOADER_DATA',str(Path(run).parent)))/'runtime-cache'
    writable.mkdir(parents=True,exist_ok=True)
    # Never consult a personal Hugging Face token cache or send telemetry.
    return dict(os.environ,HF_HOME=str(writable/'huggingface'),
                HF_HUB_DISABLE_IMPLICIT_TOKEN='1',HF_HUB_OFFLINE='1',
                HF_HUB_DISABLE_TELEMETRY='1',PYANNOTE_METRICS_ENABLED='0',
                DO_NOT_TRACK='1',OTEL_SDK_DISABLED='true',
                TRANSFORMERS_OFFLINE='1',NLTK_DATA=str(cache/'nltk'),
                HF_TOKEN='',HUGGING_FACE_HUB_TOKEN='',TEMP=str(temp),TMP=str(temp),
                PYTHONUTF8='1',PYTHONUNBUFFERED='1')


def invoke(stage,config,store,on_event=None):
    def notify(value):
        if on_event:on_event(value)
        else:print(json.dumps(value),flush=True)
    cached=store.cached(stage)
    if cached is not None:
        if stage=='extraction':
            audio=Path(config['run'])/'audio.wav'
            if not audio.is_file() or sha(audio)!=cached['result']['audio_sha256']:
                raise ValueError('Prepared audio missing or changed; use a new run directory.')
        notify(dict(event='cached',stage=stage))
        return cached
    interpreter=(Path(config.get('asr_python',ROOT/'.venv/Scripts/python.exe')) if stage in ('extraction','asr')
                 else Path(config['experimental_python']))
    job=Path(config['run'])/'config.json';atomic(job,config)
    result=Path(config['run'])/(stage+'.pending.json')
    log=Path(config['run'])/(stage+'.events.jsonl')
    started=time.perf_counter();peak=0;cancelled=False;gpu_samples=[];last_gpu_sample=0;log_position=0;pending=''
    import psutil
    with log.open('w',encoding='utf-8') as stream:
        process=subprocess.Popen([str(interpreter),str(Path(__file__)),
                                  '--stage',stage,'--config',str(job),'--result',str(result)],
                                 cwd=ROOT,env=environment(config['run']),stdout=stream,stderr=stream,
                                 creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        monitor=psutil.Process(process.pid)
        try:
            while process.poll() is None:
                if on_event:
                    with log.open('r',encoding='utf-8',errors='replace') as reader:
                        reader.seek(log_position);pending+=reader.read();log_position=reader.tell()
                    while '\n' in pending:
                        line,pending=pending.split('\n',1)
                        try:value=json.loads(line)
                        except (ValueError,TypeError):continue
                        if value.get('event')=='progress':on_event(value)
                with contextlib.suppress(psutil.Error):
                    peak=max(peak,sum(p.memory_info().rss for p in [monitor]+monitor.children(recursive=True)))
                if config['device']=='cuda' and time.monotonic()-last_gpu_sample>=1:
                    last_gpu_sample=time.monotonic()
                    with contextlib.suppress(OSError,ValueError,subprocess.SubprocessError):
                        sample=subprocess.run(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],
                                              capture_output=True,text=True,timeout=3,
                                              creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                        if sample.returncode==0:gpu_samples.append(int(sample.stdout.strip().splitlines()[0]))
                if (Path(config['run'])/'cancel').exists():
                    cancelled=True
                    # Grace period for backend checks; model kernels themselves
                    # may be non-interruptible. Kill only our worker, never app.
                    try:process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        for child in monitor.children(recursive=True):
                            with contextlib.suppress(psutil.Error):child.kill()
                        process.kill();process.wait()
                    break
                time.sleep(.1)
        finally:
            if process.poll() is None:process.kill();process.wait()
    if cancelled or (Path(config['run'])/'cancel').exists():raise InterruptedError('Cancelled; remove the run/cancel marker to resume.')
    if process.returncode or not result.is_file():
        raise RuntimeError(f'{stage} failed (exit {process.returncode}). See {log}')
    value=read(result);value.update(wall_seconds=time.perf_counter()-started,peak_process_tree_rss_bytes=peak,
                                   sampled_gpu_device_peak_used_mib=max(gpu_samples) if gpu_samples else None,
                                   gpu_measurement_scope='whole GPU including other processes; sampled, not exclusive')
    store.save(stage,value);result.unlink()
    notify(dict(event='complete',stage=stage,seconds=value['seconds'],peak_rss_bytes=peak))
    return value


def run(args):
    source=args.input.resolve(strict=True)
    if not source.is_file():raise ValueError('Input must be a local file')
    run_dir=args.run.resolve()
    if source.is_relative_to(run_dir):raise ValueError('Input must be outside the run directory')
    config=dict(input=str(source),run=str(run_dir),language=args.language,device=args.device,
                alignment_model=str(args.alignment_model.resolve()),backend=args.backend,
                experimental_python=str(args.experimental_python.resolve()),
                diarization_model=str(args.diarization_model.resolve()) if args.diarization_model else None,
                embedding_model=str(args.embedding_model.resolve()) if args.embedding_model else None,
                cluster_threshold=args.cluster_threshold)
    model_paths=[args.alignment_model]
    if args.backend=='community-1':
        if not args.diarization_model:raise ValueError('--diarization-model requires an authorized local Community-1 copy')
        model_paths.append(args.diarization_model)
    else:
        if not args.embedding_model:raise ValueError('--embedding-model is required for the experimental alternative')
        model_paths.append(args.embedding_model)
    model_hashes={}
    for directory in model_paths:
        if not directory.is_dir():raise ValueError('Local model directory missing: '+str(directory))
        for path in sorted(directory.rglob('*')):
            if path.is_file() and '.cache' not in path.relative_to(directory).parts:
                model_hashes[str(path.resolve())]=sha(path)
    digest=hashlib.sha256()
    for path in [Path(__file__).parent/name for name in ('backends.py','document.py','pipeline.py','storage.py')]:
        digest.update(path.name.encode());digest.update(path.read_bytes())
    digest.update((ROOT/'app/transcription.py').read_bytes())
    identity=dict(input_sha256=sha(source),configuration=config,implementation_sha256=digest.hexdigest(),
                  model_hashes=model_hashes,
                  baseline_dependencies_sha256=sha(ROOT/'requirements.lock.txt'),
                  experimental_dependencies_sha256=sha(Path(__file__).parent/'requirements-resolved.txt'))
    store=StageStore(run_dir,identity)
    if (run_dir/'cancel').exists():raise InterruptedError('Remove the cancel marker explicitly to resume.')
    stages={}
    stages['extraction']=invoke('extraction',config,store)
    stages['asr']=invoke('asr',config,store)
    stages['alignment']=invoke('alignment',config,store)
    diarization_stage='diarization' if args.backend=='community-1' else 'embedding_diarization'
    stages['diarization']=invoke(diarization_stage,config,store)
    # Ensure a source modified during processing is never exported as this input.
    if sha(source)!=identity['input_sha256']:raise ValueError('Source changed during processing')
    print(json.dumps(dict(event='progress',stage='association',completed=0,total=None)),flush=True)
    document=assemble(dict(input_name=source.name,input_sha256=identity['input_sha256'],
                           duration=stages['extraction']['result']['duration'],language=args.language,
                           experimental=True,asr_engine=stages['asr']['result']['engine'],
                           baseline_model=read(ROOT/'models/model-manifest.json'),
                           metrics={k:{n:v for n,v in data.items() if n!='result'} for k,data in stages.items()}),
                      stages['alignment']['result'],stages['diarization']['result'])
    store.save('document',document)
    print(json.dumps(dict(event='progress',stage='export',completed=0,total=2)),flush=True)
    # Both exports are committed only inside the dedicated experiment directory.
    txt=run_dir/'transcript.txt'
    temporary=run_dir/'transcript.txt.pending';temporary.write_text(render_txt(document),encoding='utf-8')
    temporary.replace(txt)
    atomic(run_dir/'transcript.json',document)
    print(json.dumps(dict(event='complete',stage='export',completed=2,total=2,
                          speakers=len(document['speakers']),segments=len(document['segments']),
                          output=str(run_dir)),ensure_ascii=True),flush=True)
    return document


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',choices=['extraction','asr','alignment','diarization','embedding_diarization'])
    parser.add_argument('--config',type=Path);parser.add_argument('--result',type=Path)
    parser.add_argument('--input',type=Path);parser.add_argument('--run',type=Path)
    parser.add_argument('--language',default='pt')
    parser.add_argument('--device',choices=['cuda','cpu'],default='cuda')
    parser.add_argument('--alignment-model',type=Path)
    parser.add_argument('--diarization-model',type=Path)
    parser.add_argument('--embedding-model',type=Path)
    parser.add_argument('--backend',choices=['community-1','experimental-embeddings'],default='community-1')
    parser.add_argument('--cluster-threshold',type=float,default=.35)
    parser.add_argument('--experimental-python',type=Path,default=ROOT/'data/diarization-095/env/Scripts/python.exe')
    args=parser.parse_args()
    try:
        if args.stage:
            from experiments.diarization095.backends import run_stage
            # Dependencies sometimes write informational text to stdout; stage
            # diagnostics remain private local files, never tokens or personal URLs.
            atomic(args.result,run_stage(args.stage,read(args.config)))
        else:
            if not all((args.input,args.run,args.alignment_model)):
                parser.error('--input, --run and --alignment-model are required')
            run(args)
        return 0
    except (InterruptedError,KeyboardInterrupt):
        print('Cancelled; intermediate checkpoints preserved.',file=sys.stderr);return 2
    except Exception as exc:
        print(str(exc),file=sys.stderr);return 1


if __name__=='__main__':sys.exit(main())

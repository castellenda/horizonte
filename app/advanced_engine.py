"""Application adapter around the validated PoC backends. External isolated Python."""
import hashlib
import json
import os
import re
import sys
import threading
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:]=[str(ROOT)]+[p for p in sys.path if p and Path(p).resolve() not in (ROOT,ROOT/'app')]
from app.transcription_project import atomic,create,export,save,render


def emit(event,**values):print(json.dumps(dict(event=event,**values),ensure_ascii=True),flush=True)


def execute(job):
    from app.paths import data_dir,media_tools
    from app.transcription import task_directory,extract_audio,local_identity,Cancelled
    from experiments.diarization095.storage import StageStore,sha,read
    from experiments.diarization095.pipeline import environment,invoke
    from experiments.diarization095.document import assemble
    os.environ['DOWNLOADER_DATA']=job['data_directory']
    task=task_directory(job['id']);task.mkdir(exist_ok=True);marker=task/'task.json'
    work=task/'advanced';done=task/'advanced-complete.json'
    options=job['advanced_options'];settings=job['advanced_runtime']
    if job.get('source')=='local':
        path,identity=local_identity(job['file'])
        if job.get('file_identity') and identity!=job['file_identity']:raise ValueError('O arquivo original foi alterado. Inicie uma nova tarefa.')
        job['file_identity']=identity
    if marker.exists():
        original=read(marker)
        for key in ('source','file','url','language','audio_language','destination','output','advanced_options','file_identity'):
            if original.get(key)!=job.get(key):raise ValueError('A tarefa retomada usa configurações diferentes.')
    else:atomic(marker,job)
    if done.exists():
        complete=read(done)
        if Path(complete['project_path']).is_file():emit('complete',**complete);return
    def check():
        if (task/'cancel').exists():raise InterruptedError('Transcrição avançada cancelada. Etapas concluídas foram preservadas.')
        if job.get('source')=='local' and local_identity(job['file'])[1]!=job['file_identity']:
            raise ValueError('O arquivo original foi alterado. Inicie uma nova tarefa.')
    check()
    stop=threading.Event()
    def watch():
        while not stop.wait(.1):
            if (task/'cancel').exists() and work.exists():(work/'cancel').touch()
    monitor=threading.Thread(target=watch,daemon=True);monitor.start()
    def progress(value):
        stage={'asr':'transcription'}.get(value['stage'],value['stage'])
        if value['event'] in ('complete','cached'):percent=100
        else:
            a,b=value.get('completed'),value.get('total')
            percent=min(100,max(0,a/b*100)) if a is not None and b and b>0 else None
        emit('advanced_progress',stage=stage,percent=percent,substage=value.get('substage'),completed=value['event'] in ('complete','cached'))
    try:
        os.environ.update(environment(str(work)))
        import torch
        device='cpu' if job['device']=='cpu' or not torch.cuda.is_available() else 'cuda'
        emit('device',device=device,compute_type='float16' if device=='cuda' else 'int8')
        metadata_file=task/'advanced-source.json'
        source_info=read(metadata_file) if metadata_file.exists() else None
        if not source_info or (not (work/'extraction.sha256').exists() and not Path(source_info['input']).is_file()):
            media=task/'media';media.mkdir(exist_ok=True)
            if job.get('source','url')=='url':
                from .transcription_source import extract_in_runtime
                audio,metadata=extract_in_runtime(job,settings,task,emit,check)
            else:audio,metadata=extract_audio(dict(job,action='transcribe'),media,emit,check)
            offset=float(options.get('start') or 0);end=options.get('end')
            duration=metadata.get('duration')
            if duration and (offset>=duration or (end is not None and end>duration+.1)):
                raise ValueError('Intervalo do trecho inválido.')
            if end is not None and end<=offset:raise ValueError('Intervalo do trecho inválido.')
            source_info=dict(input=str(audio),metadata=metadata,source_offset=offset)
            atomic(metadata_file,source_info)
        emit('metadata',**source_info['metadata'])
        config=dict(input=source_info['input'],run=str(work),language=job.get('language'),device=device,
            alignment_model=settings['alignment_model'],diarization_model=settings['diarization_model'],
            experimental_python=settings['python'],asr_python=settings['asr_python'],capture_language=True,
            clip_start=source_info['source_offset'],clip_end=options.get('end'),
            num_speakers=options.get('speakers_expected') or None,terms=job.get('terms'))
        # r3: on macOS the speech-recognition stage uses the same Apple GPU (MLX)
        # path as the simple mode; alignment/diarization keep their torch device.
        import sys as _sys
        if _sys.platform=='darwin' and job.get('device','auto') in ('auto','mlx'):config['asr_device']=job.get('device','auto')
        identity=dict(schema=1,source={k:job.get(k) for k in ('source','file','url','file_identity')},
            options=options,language=job.get('language'),
            models={key:sha(Path(settings[key])/'provenance.json') if (Path(settings[key])/'provenance.json').exists()
                    else sha(Path(settings[key])/('config.json' if key=='alignment_model' else 'config.yaml'))
                    for key in ('alignment_model','diarization_model')})
        store=StageStore(work,identity)
        (work/'cancel').unlink(missing_ok=True);check()
        metrics={}
        def stage(name):
            check();emit('advanced_progress',stage={'asr':'transcription'}.get(name,name),percent=None)
            value=invoke(name,config,store,progress);metrics[name]={k:v for k,v in value.items() if k!='result'}
            return value['result']
        prepared=stage('extraction');recognized=stage('asr')
        emit('log',message='Speech language: '+json.dumps(recognized.get('language_detection',{}),ensure_ascii=True))
        config['language']=recognized.get('language') or job.get('language')
        if config['language']!='pt':raise ValueError('O alinhamento avançado validado está disponível para áudio em português. A transcrição simples continua disponível.')
        aligned=stage('alignment')
        speakers_failed=None
        if options['speakers']:
            # v1.0.6.1: if separating the voices fails, the text is still delivered (without speakers)
            try:diarization=stage('diarization')
            except (InterruptedError,KeyboardInterrupt):raise
            except Exception as exc:
                speakers_failed=str(exc)[:300];emit('log',message='Diarization failed, text kept: '+speakers_failed)
                emit('speakers_failed',message=speakers_failed)
                diarization=dict(turns=[],exclusive_turns=[],backend='failed',limitations=['speaker separation failed'])
        else:diarization=dict(turns=[],exclusive_turns=[],backend='disabled',limitations=[])
        check();emit('advanced_progress',stage='association',percent=None)
        doc=assemble(dict(duration=prepared['duration'],language=config['language'],metrics=metrics,
            models=dict(whisper=read(ROOT/'models/model-manifest.json'),community1=read(Path(settings['diarization_model'])/'provenance.json'))),aligned,diarization)
        offset=source_info['source_offset']
        for row in doc['segments']+[w for s in doc['segments'] for w in s.get('words',[])]+doc['diarization'].get('turns',[])+doc['diarization'].get('exclusive_turns',[]):
            for key in ('start','end','asr_start','asr_end'):
                if isinstance(row.get(key),(int,float)):row[key]=round(row[key]+offset,6)
        doc['metadata'].update(analyzed_start=offset,analyzed_end=offset+prepared['duration'],
            timecode_reference='original_source',input_title=source_info['metadata']['title'],
            language_detection=recognized.get('language_detection'),audio_selection=source_info['metadata'].get('audio_selection'),selected_audio=source_info['metadata'].get('selected_audio'))
        project_source=dict(kind=job.get('source'),file=job.get('file'),sample_audio=str(work/'audio.wav'),
            sample_audio_offset=offset,original_identity=job.get('file_identity'),title=source_info['metadata']['title'])
        if job.get('source')=='url':project_source['url']=job['url']
        project=create(doc,project_source,options,job['id'])
        project_dir=data_dir()/'transcription/projects'/job['id'];project_dir.mkdir(parents=True,exist_ok=True)
        immutable=project_dir/'original.json'
        if not immutable.exists():atomic(immutable,doc)
        project['original_sha256']=sha(immutable)
        project_path=project_dir/'project.json';save(project,project_path)
        check();emit('advanced_progress',stage='export',percent=None)
        destination=Path(job['destination']);safe=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',source_info['metadata']['title']).strip(' .')[:90] or 'Transcrição'
        stem=safe+' [avançada-'+job['id'][:8]+']';paths=[]
        kinds=['txt','srt'] if job['output']=='both' else [job['output']]
        for kind in kinds+['json']:
            target=destination/(stem+'.'+kind)
            if target.exists():target=destination/(stem+'-'+os.urandom(4).hex()+'.'+kind)
            export(project,target,kind,options['speakers'],options['timecodes']);paths.append(str(target))
        complete=dict(paths=paths,project_path=str(project_path),preview=render(project,options['speakers'],options['timecodes'])[0],
            title=source_info['metadata']['title'],duration=prepared['duration'],device=device,segments=len(doc['segments']),
            speakers_failed=speakers_failed,terms=job.get('terms') or [],language=config['language'])
        check();atomic(done,complete);(task/'done').write_text('verified',encoding='ascii');emit('complete',**complete)
    finally:stop.set();monitor.join(timeout=1)


def main():
    try:execute(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')));return 0
    except (InterruptedError,KeyboardInterrupt):emit('cancelled',message='Transcrição avançada cancelada. Etapas concluídas foram preservadas.');return 2
    except Exception as exc:
        # All advanced inference is offline; do not emit arbitrary environment,
        # credential cache or HTTP diagnostics into the application log.
        import traceback
        emit('log',message=traceback.format_exc())
        emit('error',message=('Não foi possível carregar uma dependência de extração. Consulte os detalhes da operação.' if isinstance(exc,ImportError) else str(exc)));return 1


if __name__=='__main__':sys.exit(main())

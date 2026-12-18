"""Local transcription task engine. No Qt or download-controller state."""
import gc
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from .paths import data_dir, root, media_tools
from .runtime import extraction_message

BLOCK_SECONDS = 300
_dll_handles = []


class Cancelled(Exception): pass


def atomic_json(path, value):
    temp=path.with_suffix('.tmp'); temp.write_text(json.dumps(value,ensure_ascii=False),encoding='utf-8'); temp.replace(path)


def task_directory(identifier):
    if not re.fullmatch('[0-9a-f]{32}',identifier): raise ValueError('Identificador de tarefa inválido.')
    parent=(data_dir()/'transcription'/'tasks').resolve(); parent.mkdir(parents=True,exist_ok=True)
    task=parent/identifier
    if task.is_symlink() or task.resolve().parent!=parent: raise ValueError('Pasta de tarefa insegura.')
    return task


def cleanup_media(identifier):
    """Only remove our media subdirectory; checkpoints and user outputs survive."""
    task=task_directory(identifier); marker=task/'task.json'; media=task/'media'
    if not marker.is_file() or json.loads(marker.read_text(encoding='utf-8')).get('id')!=identifier: return
    if media.is_symlink(): raise ValueError('Pasta temporária insegura.')
    if media.exists():
        if media.resolve().parent!=task.resolve(): raise ValueError('Pasta temporária fora da tarefa.')
        shutil.rmtree(media)


def configure_runtime():
    bundle=Path(getattr(sys,'_MEIPASS',root()))
    directory=bundle/'gpu-runtime'
    if os.name=='nt' and directory.is_dir():
        _dll_handles.append(os.add_dll_directory(str(directory)))
        # Only this worker process; never the Windows/global PATH.
        os.environ['PATH']=str(directory)+os.pathsep+os.environ.get('PATH','')
    return bundle/'models'/'whisper-turbo'


def terms_prompt(terms):
    """v1.0.6.1 "Nomes e termos": the words the user wants spelled right, as Whisper's initial prompt
    (it nudges the spelling of names, brands and jargon; it never adds text). None when empty."""
    if not terms: return None
    if isinstance(terms, str): terms = [t for t in terms.replace(';', ',').split(',')]
    clean = []
    for term in terms:
        term = ' '.join(str(term).split()).strip(' ,.')
        if term and term.lower() not in [c.lower() for c in clean]: clean.append(term[:60])
    if not clean: return None
    text = ', '.join(clean)
    return (text[:400].rsplit(',', 1)[0] if len(text) > 400 else text) + '.'


def timestamp(seconds):
    value=max(0,round(seconds*1000)); hours,value=divmod(value,3600000); minutes,value=divmod(value,60000); secs,millis=divmod(value,1000)
    return f'{hours:02}:{minutes:02}:{secs:02},{millis:03}'


def export_outputs(destination, title, identifier, segments, output):
    if output not in ('both','txt','srt'): raise ValueError('Formato de exportação inválido.')
    if not segments or not any(s['text'].strip() for s in segments): raise ValueError('Nenhuma fala foi reconhecida. Nenhum arquivo vazio foi exportado.')
    destination=Path(destination).resolve(); destination.mkdir(parents=True,exist_ok=True)
    safe=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',title).strip(' .')[:100] or 'Transcrição'
    stem=safe+' ['+identifier+']'
    outputs=[]
    for extension in (('txt','srt') if output=='both' else (output,)):
        path=destination/(stem+'.'+extension)
        # A recovered task must never overwrite another task or a user's edit.
        if path.exists(): path=destination/(stem+'-'+uuid.uuid4().hex[:8]+'.'+extension)
        content=('\n'.join(s['text'].strip() for s in segments)+'\n' if extension=='txt' else
                 '\n\n'.join(f"{i}\n{timestamp(s['start'])} --> {timestamp(s['end'])}\n{s['text'].strip()}" for i,s in enumerate(segments,1))+'\n')
        temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
        try:
            with temporary.open('x',encoding='utf-8',newline='\n') as stream:
                stream.write(content); stream.flush(); os.fsync(stream.fileno())
            if temporary.read_text(encoding='utf-8')!=content: raise OSError('A exportação não passou pela verificação de leitura.')
            temporary.replace(path); outputs.append(str(path))
        finally: temporary.unlink(missing_ok=True)
    return outputs


def run_process(args, check):
    process=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                             creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    try:
        while True:
            check()
            try:
                stdout,stderr=process.communicate(timeout=.2); break
            except subprocess.TimeoutExpired: pass
        if process.returncode: raise RuntimeError(stderr.decode('utf-8','replace')[-2500:] or 'Falha no FFmpeg/FFprobe.')
        return stdout
    finally:
        if process.poll() is None: process.kill(); process.communicate()


def speech_format_context(context):
    """TikTok's bonus music.playUrl is not the spoken/mixed video soundtrack.

    Keep native format ranking and all other extractors unchanged. When the
    extractor only offers this bonus audio plus muxed video, the latter is the
    adequate source for speech. Real separate soundtrack formats remain eligible.
    """
    formats=context.get('formats') or []
    extractor=str(context.get('extractor_key') or context.get('extractor') or '').lower()
    if extractor.startswith('tiktok') and any(f.get('vcodec') not in (None,'none') and f.get('acodec') not in (None,'none') for f in formats):
        eligible=[f for f in formats if not (f.get('vcodec')=='none' and
                  (f.get('format_id')=='audio' or 'music track' in str(f.get('format_note','')).lower()))]
        if eligible:return dict(context,formats=eligible)
    return context


def local_identity(filename):
    try:
        path=Path(filename).expanduser().resolve(strict=True)
        if not path.is_file():raise OSError()
        value=path.stat()
    except (OSError,ValueError,TypeError):raise ValueError('Arquivo local não encontrado ou inacessível.')
    return path,dict(bytes=value.st_size,mtime_ns=value.st_mtime_ns,device=value.st_dev,inode=value.st_ino)


def extract_local(job,emit,check):
    path,identity=local_identity(job.get('file'))
    if job.get('file_identity') and identity!=job['file_identity']:
        raise ValueError('O arquivo original foi alterado. Inicie uma nova tarefa.')
    emit('stage',message='Preparando o áudio do arquivo local.')
    ffmpeg,ffprobe=media_tools()
    try:
        info=json.loads(run_process([ffprobe,'-v','error','-show_format','-show_streams','-of','json',str(path)],check))
    except (RuntimeError,ValueError) as exc:
        raise ValueError('Arquivo inválido ou corrompido. Não foi possível ler a mídia.') from exc
    streams=[stream for stream in info.get('streams',[]) if stream.get('codec_type')=='audio']
    if not streams:raise ValueError('O arquivo local não contém uma faixa de áudio utilizável.')
    durations=[info.get('format',{}).get('duration')]+[stream.get('duration') for stream in streams]
    values=[]
    for value in durations:
        try:
            duration=float(value)
            if math.isfinite(duration) and duration>0:values.append(duration)
        except (TypeError,ValueError):pass
    if not values:raise ValueError('Duração do áudio inválida.')
    metadata=dict(title=path.stem,duration=max(values),platform='Arquivo local')
    check();emit('metadata',**metadata);emit('audio_progress',downloaded=identity['bytes'],total=identity['bytes'],percent=100)
    return path,metadata


def extract_audio(job, media, emit, check):
    if job.get('source','url')=='local':return extract_local(job,emit,check)
    if job.get('source','url')!='url':raise ValueError('Origem de conteúdo inválida.')
    from yt_dlp import YoutubeDL
    from yt_dlp.postprocessor import PostProcessor
    from .catalog import validate_url
    from .runtime import extraction_options
    from .vimeo import is_vimeo, extract_metadata
    from .presentation import platform_name
    url=validate_url(job['url']); paths=[]
    class Logger:
        def debug(self,message): pass
        def warning(self,message): emit('log',message=str(message))
        def error(self,message): emit('log',message=extraction_message(message))
    class Capture(PostProcessor):
        def run(self,info):
            from .audio_tracks import selected_diagnostic
            metadata['selected_audio']=selected_diagnostic(info)
            emit('log',message='Audio selected: '+json.dumps(metadata['selected_audio'],ensure_ascii=True))
            paths.append(info['filepath']);return [],info
    class SpeechFormats(PostProcessor):
        def run(self,info):
            selected=speech_format_context(info)
            if selected is not info:
                emit('log',message='A faixa musical avulsa não contém a voz do vídeo; usando a trilha do vídeo temporário.')
            return [],selected
    def progress(info):
        check(); total=info.get('total_bytes') or info.get('total_bytes_estimate')
        emit('audio_progress',downloaded=info.get('downloaded_bytes',0),total=total,
             percent=(info.get('downloaded_bytes',0)/total*100 if total else None))
    options=dict(extraction_options(),quiet=True,logger=Logger(),noplaylist=True,ignoreerrors=False,
                 socket_timeout=20,retries=2,extractor_retries=1,format='bestaudio/best',
                 outtmpl=str(media/'source.%(ext)s'),windowsfilenames=True,progress_hooks=[progress],
                 postprocessor_hooks=[lambda event:check()],allow_unplayable_formats=False)
    emit('stage',message='Analisando o link…')
    with YoutubeDL(options) as ydl:
        ydl.add_post_processor(SpeechFormats(ydl),when='pre_process')
        info=(extract_metadata(ydl,url,check,lambda message:emit('log',message=message)) if is_vimeo(url)
              else ydl.extract_info(url,download=False))
        check()
        if not info: raise ValueError('Não foi possível analisar este link.')
        from .audio_tracks import choose_context
        info,audio_selection=choose_context(info,job.get('audio_language'))
        emit('log',message='Audio selection: '+json.dumps(audio_selection,ensure_ascii=True))
        if info.get('entries') is not None: raise ValueError('Use o link de um vídeo individual para transcrever.')
        metadata=dict(audio_selection=audio_selection,title=info.get('title') or info.get('id') or 'Transcrição',duration=info.get('duration'),platform=platform_name(url,info.get('extractor')),thumbnail=info.get('thumbnail'))
        emit('metadata',**metadata)
        if job.get('action')=='analyze': return None,metadata
        emit('stage',message='Extraindo o áudio temporário…')
        ydl.add_post_processor(Capture(ydl),when='after_move')
        ydl.process_ie_result(info,download=True)
    if not paths: raise RuntimeError('O extrator não retornou o áudio final.')
    path=Path(paths[-1]).resolve()
    if not path.is_relative_to(media.resolve()) or not path.is_file(): raise ValueError('Áudio temporário fora da tarefa.')
    return path,metadata


def candidate_devices(requested, ct2):
    if requested not in ('auto','cuda','cpu'): raise ValueError('Modo de processamento inválido.')
    if requested!='cpu':
        try:
            if ct2.get_cuda_device_count():
                types=ct2.get_supported_compute_types('cuda')
                for kind in ('float16','int8_float16','int8_float32','float32'):
                    if kind in types: yield 'cuda',kind
        except (RuntimeError,ValueError): pass
    yield 'cpu','int8' if 'int8' in ct2.get_supported_compute_types('cpu') else 'float32'


def execute(job,emit):
    job=dict(job)
    if job.get('source','url')=='local':
        local_path,current_identity=local_identity(job.get('file'))
        if job.get('file_identity') and current_identity!=job['file_identity']:
            raise ValueError('O arquivo original foi alterado. Inicie uma nova tarefa.')
        job['file']=str(local_path);job['file_identity']=current_identity
    identifier=job['id']; task=task_directory(identifier); task.mkdir(exist_ok=True)
    if job.get('source','url')=='local' and local_path.is_relative_to(task.parent.resolve()):
        raise ValueError('Escolha um arquivo fora da área temporária de transcrição.')
    marker=task/'task.json'; checkpoint=task/'checkpoint.json'
    if marker.exists():
        original=json.loads(marker.read_text(encoding='utf-8'))
        if original.get('source','url')!=job.get('source','url'):
            raise ValueError('A tarefa retomada usa configurações diferentes.')
        for key in ('url','language','audio_language','output','destination','file','file_identity'):
            if original.get(key)!=job.get(key): raise ValueError('A tarefa retomada usa configurações diferentes.')
    else: atomic_json(marker,job)
    def check():
        if (task/'cancel').exists(): raise Cancelled()
        if job.get('source','url')=='local' and local_identity(job['file'])[1]!=job['file_identity']:
            raise ValueError('O arquivo original foi alterado. Inicie uma nova tarefa.')
    media=task/'media'; media.mkdir(exist_ok=True)
    started=time.monotonic()
    model=None
    try:
        audio,metadata=extract_audio(job,media,emit,check)
        if job.get('action')=='analyze': emit('analyzed',**metadata); return
        ffmpeg,ffprobe=media_tools()
        if job.get('source','url')=='local':duration=metadata['duration']
        else:
            probe=json.loads(run_process([ffprobe,'-v','error','-show_format','-of','json',str(audio)],check))
            duration=float(probe['format']['duration'])
        if not math.isfinite(duration) or duration<=0: raise ValueError('Duração do áudio inválida.')
        if job.get('review_audio') and job.get('source','url')=='url':
            review=task/'review'
            if review.is_symlink():raise ValueError('Pasta temporária insegura.')
            review.mkdir(exist_ok=True)
            retained=review/(uuid.uuid4().hex+audio.suffix)
            audio=audio.replace(retained)
        model_path=configure_runtime()
        if not (model_path/'model.bin').is_file(): raise RuntimeError('Modelo Whisper Turbo ausente. Reinstale o Horizon Downloader.' if sys.platform=='darwin' else 'Modelo Whisper Turbo ausente. Reinstale a distribuição completa da versão 0.7.')
        import ctranslate2
        from faster_whisper import WhisperModel
        requested=job.get('device','auto')
        if sys.platform=='darwin':
            from .asr_backends import candidates
            devices=iter(candidates(requested))
        else:
            devices=iter(candidate_devices(requested,ctranslate2))
        model=None; device=None; compute=None
        def load_next(reason=None):
            nonlocal model,device,compute
            if model is not None and hasattr(model,'close'):model.close()
            model=None; gc.collect()
            if reason: emit('log',message='Tentando alternativa de processamento: '+str(reason)[:800])
            while True:
                try: device,compute=next(devices)
                except StopIteration:
                    if requested=='mlx':raise RuntimeError('GPU Apple (MLX) indisponível. Selecione CPU (compatibilidade) ou instale o runtime MLX.')
                    raise RuntimeError('Não foi possível executar o Whisper Turbo na GPU nem na CPU.')
                emit('stage',message=('Carregando Whisper Turbo na GPU Apple (MLX)…' if device=='mlx' else 'CPU: o processamento poderá ser mais demorado.' if device=='cpu' else 'Carregando Whisper Turbo na GPU…'))
                emit('device',device=device,compute_type=compute)
                try:
                    if device=='mlx':
                        from .asr_backends import MLXBackend
                        model=MLXBackend(check,media)
                    else:
                        model=WhisperModel(str(model_path),device=device,compute_type=compute,
                                           cpu_threads=max(1,min(8,(os.cpu_count() or 2)//2)),num_workers=1,local_files_only=True)
                    return
                except (RuntimeError,ValueError,OSError) as exc:
                    if device=='cpu': raise
                    emit('log',message=str(exc))
        check(); load_next()
        state=json.loads(checkpoint.read_text(encoding='utf-8')) if checkpoint.exists() else dict(duration=duration,blocks=[],segments=[])
        if abs(state['duration']-duration)>.5: raise ValueError('A origem mudou de duração. Inicie uma nova tarefa para evitar timestamps incorretos.')
        language=job.get('language') or state.get('language')
        if not language:
            from .speech_language import detect
            while True:
                try:
                    language,diagnostic=detect(model,audio,duration,media,check);break
                except ValueError as exc:
                    if getattr(exc,'diagnostic',None):
                        state['language_detection']=exc.diagnostic;atomic_json(checkpoint,state)
                        emit('log',message='Speech language: '+json.dumps(exc.diagnostic,ensure_ascii=True))
                    raise
                except RuntimeError as exc:
                    if device=='cpu':raise
                    load_next(exc)
            state['language_detection']=diagnostic
        diagnostic=dict(state.get('language_detection') or {},requested_language=job.get('language'),detected_language=None if job.get('language') else language,method='manual' if job.get('language') else (state.get('language_detection') or {}).get('method','saved-checkpoint'))
        state['language_detection']=diagnostic
        emit('log',message='Speech language: '+json.dumps(diagnostic,ensure_ascii=True))
        state['language']=language
        atomic_json(checkpoint,state)
        if job.get('advanced_metadata') and language!='pt':
            raise ValueError('O alinhamento avançado validado está disponível para áudio em português. A transcrição simples continua disponível.')
        total=math.ceil(duration/BLOCK_SECONDS)
        for index in range(total):
            check()
            if index in state['blocks']: continue
            core=index*BLOCK_SECONDS; end=min(duration,core+BLOCK_SECONDS)
            begin=max(0,core-1); stop=min(duration,end+1); chunk=media/'chunk.wav'
            emit('stage',message=f'Transcrevendo bloco {index+1}/{total}…')
            run_process([ffmpeg,'-nostdin','-hide_banner','-loglevel','error','-y','-ss',str(begin),'-i',str(audio),
                         '-t',str(stop-begin),'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',str(chunk)],check)
            # r6: songs - VAD discards most of the singing; such blocks are transcribed without it.
            from .speech_activity import policy,drop_low_confidence_repeats
            use_vad,activity=policy(chunk)
            state.setdefault('activity',{})[str(index)]=activity
            if not use_vad:emit('log',message='Bloco '+str(index+1)+': música detectada (VAD manteria '+str(round(activity['vad_speech']*100))+'% de um áudio '+str(round(activity['active']*100))+'% ativo); transcrevendo sem filtro de voz.')
            while True:
                accepted=[]
                try:
                    segments,info=model.transcribe(str(chunk),language=language,beam_size=5,
                                                   vad_filter=use_vad,condition_on_previous_text=False,
                                                   initial_prompt=terms_prompt(job.get('terms')))
                    # The speech-based decision stays consistent across blocks.
                    for segment in segments:
                        check(); a=max(0,begin+segment.start); b=min(duration,begin+segment.end)
                        midpoint=(a+b)/2
                        if segment.text.strip() and core<=midpoint<end:
                            accepted.append(dict(start=a,end=max(a,b),text=segment.text.strip(),avg_logprob=getattr(segment,'avg_logprob',0)))
                        elapsed=time.monotonic()-started; progress=min(end,begin+segment.end)
                        # ETA only after actual transcription progress, never during model load.
                        emit('transcription_progress',percent=min(99,progress/duration*100),elapsed=elapsed,
                             eta=(elapsed/progress*(duration-progress) if progress>=30 and not state['blocks'] else None))
                    break
                except RuntimeError as exc:
                    if device=='cpu': raise
                    load_next(exc)  # Retry this whole uncommitted block; never duplicate segments.
            if not use_vad:
                accepted,dropped=drop_low_confidence_repeats(accepted)
                if dropped:activity['dropped_repeats']=dropped
            for row in accepted:row.pop('avg_logprob',None)  # the saved segments keep their original shape
            state['segments'].extend(accepted); state['segments'].sort(key=lambda s:s['start'])
            state['blocks'].append(index); atomic_json(checkpoint,state)
            chunk.unlink(missing_ok=True)
            emit('transcription_progress',percent=end/duration*100,elapsed=time.monotonic()-started,eta=None)
        check(); emit('stage',message='Exportando e verificando a transcrição…')
        outputs=export_outputs(job['destination'],metadata['title'],identifier,state['segments'],job['output'])
        review_result=(dict(review_segments=state['segments'],review_source=dict(kind=job.get('source','url'),file=str(audio),title=metadata['title'])) if job.get('review_audio') else {})
        if review_result and job.get('source','url')=='local':
            # r4: keep the ORIGINAL file (not the temporary review audio) for "Gerar corte".
            review_result['review_source'].update(original_file=job.get('file'),original_identity=job.get('file_identity'))
        if review_result and job.get('source','url')=='url':review_result['review_source']['url']=job['url']
        emit('complete',paths=outputs,title=metadata['title'],duration=duration,device=device,compute_type=compute,
             elapsed=time.monotonic()-started,segments=len(state['segments']),language=language,terms=list(job.get('terms') or []),
             preview='\n'.join(s['text'] for s in state['segments'])[:250000],**review_result)
        (task/'done').write_text('verified',encoding='ascii')
    finally:
        if model is not None and hasattr(model,'close'):model.close()
        cleanup_media(identifier)


def main(job_file):
    from .worker import emit
    job=json.loads(Path(job_file).read_text(encoding='utf-8'))
    try: execute(job,emit); return 0
    except Cancelled:
        emit('cancelled',message='Transcrição cancelada. Blocos concluídos foram preservados para retomada.'); return 2
    except Exception as exc:
        import traceback
        message=extraction_message(exc)
        emit('log',message=message if message!=str(exc) else traceback.format_exc())
        emit('error',message=message or 'Não foi possível concluir a transcrição.'); return 1

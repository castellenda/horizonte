import json
import hashlib
import shutil
import sys
import traceback
import uuid
from pathlib import Path
from .catalog import validate_url, summarize
from .paths import media_tools,data_dir
from .verification import verify
from .progress import TransferProgress
from .runtime import extraction_options, select_entry, extraction_message
from .vimeo import is_vimeo, metadata_options, extract_metadata


def probe_duration(info, ffprobe):
    """c046: the duration of a video whose site does not tell it, read by ffprobe from one of its addresses (with
    the site's headers). Best effort: None when nothing answers in 20 s."""
    import subprocess
    formats = [f for f in (info.get('formats') or []) if f.get('url') and f.get('protocol') in ('https', 'http', 'm3u8', 'm3u8_native')]
    formats.sort(key=lambda f: (f.get('vcodec') == 'none', f.get('height') or 0))   # video first, lightest first
    if info.get('url') and not formats: formats = [info]
    for f in formats[:3]:
        headers = ''.join(f'{k}: {v}\r\n' for k, v in (f.get('http_headers') or info.get('http_headers') or {}).items())
        command = [ffprobe, '-v', 'error'] + (['-headers', headers] if headers else []) + [
            '-show_entries', 'format=duration:stream=duration', '-of', 'default=noprint_wrappers=1:nokey=1', f['url']]
        try:
            out = subprocess.run(command, capture_output=True, text=True, timeout=20).stdout
        except (subprocess.SubprocessError, OSError):
            continue
        values = []
        for line in out.split():   # 'N/A' on some fragmented files: the stream's own duration then
            try: values.append(float(line))
            except ValueError: pass
        if values and max(values) > 0: return max(values)
    return None


def emit(event, **values):
    sys.stdout.write(json.dumps({'event': event, **values}, ensure_ascii=True) + '\n')
    sys.stdout.flush()


class Logger:
    last_error = None
    def debug(self, message):
        pass

    def warning(self, message):
        emit('log', message=str(message))

    def error(self, message):
        mapped = extraction_message(message)
        if mapped != str(message): self.last_error = mapped
        emit('log', message=mapped)


CLIP_ATTEMPTS = 3


def execute(job):
    if job.get('clip') and job.get('action') in ('download','queued_download'):
        from .partial_download import Workspace
        with Workspace(job,data_dir()) as workspace:
            # v1.0.4: YouTube sometimes refuses one of FFmpeg's range requests mid-cut ("ffmpeg exited
            # with code 8", about 1 in 4 tries on the same interval). Each new attempt extracts fresh
            # stream URLs; nothing else changes (still the exact interval, never a full download).
            for attempt in range(1, CLIP_ATTEMPTS + 1):
                try:
                    return _replan_once(dict(job,_partial_workspace=workspace), _execute)
                except Exception as exc:
                    transient = 'ffmpeg exited with code' in str(exc)
                    cancelled = bool(job.get('_cancel_path') and Path(job['_cancel_path']).exists())
                    if not transient or cancelled:
                        raise
                    if attempt == CLIP_ATTEMPTS:
                        raise RuntimeError('O YouTube interrompeu o corte do trecho ' + str(CLIP_ATTEMPTS)
                                           + ' vezes seguidas (FFmpeg). Tente de novo em instantes.') from exc
                    emit('log', message=f'FFmpeg interrompido pelo servidor; nova tentativa {attempt + 1}/{CLIP_ATTEMPTS} com endereços novos.')
                    emit('stage', phase='processing', message='Cortando o trecho…', detail=f'Nova tentativa {attempt + 1} de {CLIP_ATTEMPTS}')
    return _replan_once(job, _execute)


FORMAT_GONE = 'Requested format is not available'


def _replan_once(job, run):
    """v1.0.5: the plan (format ids) comes from an earlier extraction. When YouTube serves a
    different format list at download time (player changes, challenge solving partly failing),
    yt-dlp stops with "Requested format is not available". Re-read the formats once and pick
    again with the same rules and the same ceiling; never a silent change of kind or container."""
    try:
        return run(job)
    except Exception as exc:
        cancelled = bool(job.get('_cancel_path') and Path(job['_cancel_path']).exists())
        if (FORMAT_GONE not in str(exc) or cancelled or job.get('_replanned')
                or job.get('action') not in ('download', 'queued_download') or is_vimeo(job.get('url', ''))):
            raise
        from yt_dlp import YoutubeDL
        from .playlists import select_playlist_format
        emit('log', message='Formato escolhido não está mais disponível; lendo os formatos de novo (1 tentativa).')
        emit('stage', phase='starting', message='Atualizando os formatos do vídeo…', detail='O site mudou a lista de formatos; escolhendo de novo com as mesmas opções.')
        options = {'quiet': True, 'no_warnings': True, 'logger': Logger(), 'noplaylist': True, 'socket_timeout': 30,
                   'retries': 3, 'cachedir': False, 'format_sort': ['res', 'quality', 'fps', 'hdr:12', 'vcodec', 'channels', 'acodec', 'br', 'asr']}
        options.update(extraction_options())
        with YoutubeDL(options) as ydl:
            info = select_entry(ydl.extract_info(validate_url(job['url']), download=False), job.get('entry_index'), job.get('entry_id'))
        ceiling = job.get('height') if job.get('action') == 'queued_download' else (job.get('selected_height') or job.get('height'))
        selected, plan = select_playlist_format(summarize(info, job.get('audio_language')), job['kind'], job['container'], ceiling)
        retry = dict(job, action='download', plan=plan, selected_has_video=selected['has_video'], _replanned=True)
        if selected.get('height'): retry['selected_height'] = selected['height']
        return run(retry)


def _execute(job):
    from yt_dlp import YoutubeDL
    def check_cancelled():
        if job.get('_cancel_path') and Path(job['_cancel_path']).exists():
            from .playlist_queue import QueueCancelled
            raise QueueCancelled()

    def extract(ydl, item_url):
        if is_vimeo(item_url):
            return extract_metadata(ydl, item_url, check_cancelled, lambda message: emit('log', message=message))
        return ydl.extract_info(item_url, download=False)
    options = {'quiet': True, 'no_warnings': False, 'logger': Logger(), 'noplaylist': True,
               'socket_timeout': 30, 'retries': 3, 'ignoreerrors': False, 'cachedir': False,
               'overwrites': False, 'allow_unplayable_formats': False,
               'format_sort': ['res', 'quality', 'fps', 'hdr:12', 'vcodec', 'channels', 'acodec', 'br', 'asr']}
    options.update(extraction_options())
    if job.get('entry_index'):
        options.update(noplaylist=False, playlist_items=str(job['entry_index']))
    if job['action'] == 'playlist_download':
        from .playlist_queue import QueueFile, run_queue
        queue = QueueFile.load(job['manifest']) if job.get('manifest') else QueueFile.create(
            job['playlist'], job['selected'], job['policy'], job['destination'])
        def metadata(item_url, entry_index=None, entry_id=None):
            settings = dict(options)
            if entry_index: settings.update(noplaylist=False, playlist_items=str(entry_index))
            if is_vimeo(item_url): settings = metadata_options(settings)
            with YoutubeDL(settings) as ydl:
                return summarize(select_entry(extract(ydl, validate_url(item_url)), entry_index, entry_id),job.get('policy',{}).get('audio_language'))
        mode = job.get('verify_mode', 'fast')
        return run_queue(queue, metadata, lambda item: execute(dict(item, verify_mode=item.get('verify_mode', mode))), emit)
    url = validate_url(job['url'])
    if is_vimeo(url): options = metadata_options(options)
    if job['action'] == 'preview_clip':
        # c041: the sticker preview - a light (up to 360p), short local copy of the stretch around the window.
        # c042: with its download progress, for the ring on the preview.
        # (c040 gave the player the site's address; YouTube refused it without yt-dlp's headers.)
        from .sticker_preview import fetch_preview
        path = fetch_preview(dict(options, noplaylist=True), url, float(job.get('start') or 0), float(job['end'] if job.get('end') is not None else 20),
                             job['target'], media_tools()[0], check_cancelled, float(job.get('total') or 0),
                             lambda percent: emit('preview_progress', percent=percent))
        emit('preview', path=str(path))
        return
    if job['action'] == 'analyze':
        scope = job.get('scope', 'auto')
        discovery = dict(options, noplaylist=scope == 'video', extract_flat='in_playlist' if scope != 'video' else False,
                         lazy_playlist=True, ignoreerrors=True)
        if scope=='mix':
            limit=job.get('mix_limit')
            if type(limit) is not int or limit not in (10,20,50,100):raise ValueError('Invalid Mix limit')
            discovery.update(noplaylist=False,playlistend=limit,playlist_items=f'1:{limit}')
        if is_vimeo(url): discovery['ignoreerrors'] = False
        with YoutubeDL(discovery) as ydl:
            info = extract(ydl, url)
            if not info: raise ValueError(options['logger'].last_error or 'Não foi possível analisar o endereço. Consulte os detalhes da operação.')
            if info.get('_type') in ('playlist', 'multi_video') or info.get('entries') is not None:
                from .playlists import playlist_summary
                playlist = playlist_summary(info, url, lambda count: emit('discovery', count=count),limit=job['mix_limit'] if scope=='mix' else None)
                emit('playlist', playlist=playlist)
                return
            if scope=='mix':raise ValueError('Não foi possível enumerar este Mix. Selecione o vídeo atual ou tente novamente.')
            catalog = summarize(info,job.get('audio_language'))
            if not catalog.get('duration'):
                # c046: some sites (Instagram Reels) do not tell the duration; the sticker and the clip need it
                found = probe_duration(info, media_tools()[1])
                if found: catalog['duration'] = found; emit('log', message=f'Duration measured with ffprobe: {found:.2f}s')
            if is_vimeo(url):
                catalog.update(source_url=url, extraction_url=info['horizonte_extraction_url'])
            emit('catalog', catalog=catalog)
        return
    if job['action'] == 'queued_download':
        from .playlists import select_playlist_format
        with YoutubeDL(dict(options, extract_flat='in_playlist', lazy_playlist=True)) as ydl:
            info = extract(ydl, url)
        check_cancelled()
        if not info or info.get('_type') in ('playlist', 'multi_video') or info.get('entries') is not None:
            raise ValueError('Adicione vídeos individuais à fila. Para playlists, use a análise de playlist.')
        catalog = summarize(info,job.get('audio_language'))
        selected, plan = select_playlist_format(catalog, job['kind'], job['container'], job.get('height'))
        job = dict(job, plan=plan, selected_has_video=selected['has_video'])
        emit('queue_metadata', title=catalog['title'])
    from yt_dlp.postprocessor import PostProcessor
    ffmpeg, ffprobe = media_tools()
    destination = Path(job['destination']).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    paths = []
    aggregate = TransferProgress(job['plan'].get('parts') or [{'id': part} for part in job['plan']['format'].split('+')])

    class KeepPartsInStaging(PostProcessor):
        """r6 fix: with keepvideo, yt-dlp moves the separate video/audio parts
        (".f401.mp4", ".f140.m4a") next to the final file after merging, so one
        download left three files. Parts downloaded into this job's staging stay
        there and are removed with it after verification; files outside staging
        (reused inputs) are never touched."""
        def run(self, info):
            keep_parts_in_staging(info, staging)
            return [], info

    class UniqueName(PostProcessor):
        """r6 (03/11): adding the same video again must download it again, with the settings
        chosen now. yt-dlp (overwrites=False) skipped the transfer when the destination already
        had "Title [id].ext" and reported that old file - so a 240p request ended as the 1080p
        file of an earlier download. Existing files are never touched: the new one gets the
        next free " (2)", " (3)"... name. Runs before yt-dlp builds the file names."""
        def run(self, info):
            info['horizon_copy']=''
            names={entry.name.casefold() for entry in destination.iterdir()}
            def taken(stem):
                return any(name==stem or name.startswith(stem+'.') for name in names)
            for number in range(1,1000):
                info['horizon_copy']='' if number==1 else f' ({number})'
                name=Path(self._downloader.prepare_filename(info)).name
                stem=name[:-len(info['ext'])-1] if info.get('ext') and name.endswith('.'+info['ext']) else Path(name).stem
                if not taken(stem.casefold()):break
            if info['horizon_copy']:emit('log',message='Arquivo com o mesmo nome já existe no destino; salvando como: '+name)
            return [], info

    class CaptureFinal(PostProcessor):
        def run(self, info):
            from .audio_tracks import selected_diagnostic
            emit('log',message='Audio selected: '+json.dumps(selected_diagnostic(info),ensure_ascii=True))
            paths.append(info['filepath'])
            return [], info

    BOOKKEEPING = {cls.pp_key() for cls in (UniqueName, KeepPartsInStaging, CaptureFinal)}  # yt-dlp's own names

    def progress(data):
        check_cancelled()
        total = data.get('total_bytes') or data.get('total_bytes_estimate') or 0
        info = data.get('info_dict') or {}
        values = aggregate.update(info.get('format_id', 'unknown'), data.get('downloaded_bytes') or 0,
                                  total, data.get('status'), data.get('speed') or 0, data.get('eta'))
        emit('progress', status=data.get('status'), downloaded=data.get('downloaded_bytes') or 0,
             total=total, speed=data.get('speed') or 0, eta=data.get('eta'),
             filename=Path(data.get('filename') or '').name,
             media_kind='audio' if info.get('vcodec') == 'none' else 'video', **values)
        if job.get('_playlist_item'):
            context = job['_playlist_item']
            percent = (job['_queue_done'] + (values['percent'] or 0) / 100) / context['total'] * 100
            emit('queue_progress', done=job['_queue_done'], total=context['total'], percent=percent)

    def postprocess(data):
        check_cancelled()
        name = str(data.get('postprocessor', 'FFmpeg'))
        # r6 (03/11): our own bookkeeping steps are not media work. The clip guard runs right
        # before FFmpeg cuts the interval, so it marks the cut ("Processando…"), not the end.
        if name in BOOKKEEPING:return
        if name == 'ClipGuard':
            if data.get('status') == 'started':emit('stage', phase='processing', message='Cortando o trecho…', detail='FFmpeg: corte com recodificação')
            return
        emit('stage', phase='processing', message='Combinando vídeo e áudio…' if 'Merger' in name else 'Preparando o arquivo final…',
             detail='Processando mídia: ' + name)

    # A conversion must never consume a previously completed file as input.
    # Stable per-selection staging also preserves partial transfers for retries.
    staging_parent=(data_dir()/'download-temporary').resolve()
    staging_parent.mkdir(parents=True,exist_ok=True)
    selection={key:job.get(key) for key in ('url','kind','container','height','entry_index','entry_id','filename_prefix')}
    selection['destination']=str(destination)
    identifier=hashlib.sha256(json.dumps(selection,sort_keys=True).encode('utf-8')).hexdigest()[:24]
    staging=staging_parent/identifier
    if not job.get('_partial_workspace') and (staging.is_symlink() or staging.resolve().parent!=staging_parent):
        raise ValueError('Pasta temporaria insegura.')
    workspace=job.get('_partial_workspace')
    if workspace:staging=workspace.path
    else:staging.mkdir(exist_ok=True)
    options.update({'ffmpeg_location': str(Path(ffmpeg).parent), 'format': job['plan']['format'],
                    'paths': {'home': str(destination), 'temp': str(staging)},
                    'keepvideo': True,  # Reused completed inputs are read-only; staging is cleaned after verification.
                    'outtmpl': job.get('filename_prefix', '') + '%(title).160B [%(id)s]%(horizon_copy|)s.%(ext)s',
                    'windowsfilenames': True, 'progress_hooks': [progress], 'postprocessor_hooks': [postprocess]})
    postprocessors = []
    if job['kind'] == 'video':
        options['merge_output_format'] = job['container']
        postprocessors.append({'key': 'FFmpegVideoRemuxer', 'preferedformat': job['container']})
    elif job['container'] != 'original':
        postprocessors.append({'key': 'FFmpegExtractAudio', 'preferredcodec': job['container'], 'preferredquality': '192'})
    elif job.get('selected_has_video'):
        postprocessors.append({'key': 'FFmpegExtractAudio', 'preferredcodec': 'best'})
    options['postprocessors'] = postprocessors
    if workspace:
        clip=job['clip']
        from .partial_download import label
        options['paths']={'home':str(staging),'temp':str(staging)}
        options['outtmpl']='%(title).100B [%(id)s] ['+label(clip).replace(':','-')+'] ['+clip['task_id']+'].%(ext)s'
        options['keepvideo']=False
        emit('log',message='Partial task '+clip['task_id']+' '+label(clip)+'; FFmpeg partial transport; accurate recoding; no full fallback.')
    with YoutubeDL(options) as ydl:
        if workspace:
            from .partial_download import configure
            configure(ydl,job)
        if not workspace and not job.get('_playlist_item'):ydl.add_post_processor(UniqueName(ydl), when='video')
        ydl.add_post_processor(KeepPartsInStaging(ydl), when='post_process')
        ydl.add_post_processor(CaptureFinal(ydl), when='after_move')
        if is_vimeo(url):
            # Resolve metadata before downloading. A failed transfer or FFmpeg
            # operation must never start another route or duplicate a download.
            # queued_download already resolved this same URL to plan formats.
            # Reuse that metadata rather than repeating the Vimeo/API requests.
            metadata = info if job['action'] == 'queued_download' else extract(ydl, url)
            check_cancelled()
            # Metadata retries are bounded by our routing policy. Transfers
            # retain the existing retry budget, including individual fragments.
            ydl.params.update(retries=3, fragment_retries=3)
            downloaded = ydl.process_ie_result(metadata, download=True)
        else:
            downloaded = ydl.extract_info(url, download=True)
        info = select_entry(downloaded, job.get('entry_index'), job.get('entry_id'))
    if not paths:
        raise RuntimeError('O motor não informou o caminho do arquivo final.')
    path = str(Path(paths[-1]).resolve())
    check_cancelled()
    mode = 'full' if job.get('verify_mode') == 'full' else 'fast'
    emit('stage', phase='finishing', message='Verificando arquivo…', detail=('Inspeção com ffprobe e decodificação completa com FFmpeg.' if mode == 'full'
         else 'Inspeção com ffprobe, leitura de todos os pacotes e decodificação de início, meio e fim.'))
    try:
        verification = verify(path, ffmpeg, ffprobe, job['plan']['expect_video'], job['plan']['expect_audio'], mode)
    except Exception as exc:
        if job.get('_playlist_item') and Path(path).parent == destination and Path(path).name.startswith(job['filename_prefix']):
            from .playlist_queue import UnverifiedOutputError
            preserved = Path(path).with_name(Path(path).name + '.unverified-' + uuid.uuid4().hex[:8])
            Path(path).rename(preserved)
            emit('log', message='Arquivo incompleto preservado em: ' + str(preserved))
            raise UnverifiedOutputError(str(exc)) from exc
        raise
    check_cancelled()
    # Add only presentation metadata to the existing verified completion event.
    # The queue and all extraction/format/download decisions remain unchanged.
    from .presentation import platform_name
    metadata = {'source_url': url, 'platform': platform_name(url, info.get('extractor_key')),
                'content_type': job['kind'], 'height': verification.get('height'),
                'thumbnail_url': info.get('thumbnail'),
                'author': info.get('uploader') or info.get('channel') or info.get('creator')}
    if workspace:
        from .partial_download import verify_interval,snapshot
        verify_interval(verification,job['clip'])
        path=workspace.publish(path)
        metadata['partial']=snapshot(job)
    # Only successful transfers discard their own staging; failures retain resumable parts.
    if staging.resolve().parent==staging_parent and not staging.is_symlink():shutil.rmtree(staging,ignore_errors=True)
    result = {'path': path, 'title': info.get('title'), 'verification': verification, 'metadata': metadata}
    emit('item_complete' if job.get('_playlist_item') else 'complete', **result)
    return result


def keep_parts_in_staging(info, staging):
    """Drop from yt-dlp's move list the kept intermediate files that live in staging."""
    moves = info.get('__files_to_move') or {}
    root = Path(staging).resolve()
    for source in list(moves):
        try:
            inside = Path(source).resolve().is_relative_to(root)
        except OSError:
            inside = False
        if inside and source != info.get('filepath') and not moves[source]:
            del moves[source]
    return info


def main(job_path):
    try:
        job = json.loads(Path(job_path).read_text(encoding='utf-8'))
        import os
        if os.name!='nt':
            # r5: every worker (analysis, download, playlist, clip) leads its own
            # process group, so cancelling also stops the FFmpeg it spawned.
            try:os.setsid()
            except OSError:pass  # Already a group leader (e.g. started detached).
        execute(job)
        return 0
    except Exception as exc:
        message = extraction_message(exc)
        emit('error', message=message, detail=message if message != str(exc) else traceback.format_exc())
        return 1


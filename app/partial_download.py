"""Task-scoped partial transfers. Legacy full downloads never enter this module."""
import copy
import hashlib
import json
import math
import os
import re
import shutil
import uuid
from pathlib import Path


def seconds(text):
    if not re.fullmatch(r'(?:\d{2,}:)?\d{2}:\d{2}', str(text).strip()):
        raise ValueError('Use MM:SS ou HH:MM:SS.')
    parts = [int(x) for x in text.strip().split(':')]
    if parts[-1] >= 60 or (len(parts) == 3 and parts[-2] >= 60):
        raise ValueError('Minutos/segundos inválidos.')
    return sum(n * 60 ** i for i, n in enumerate(reversed(parts)))


def timestamp(value):
    n = int(value)
    return f'{n//3600:02}:{n//60%60:02}:{n%60:02}'


def validate(clip):
    if not isinstance(clip, dict) or clip.get('schema') != 1:
        raise ValueError('Registro do trecho inválido.')
    if not re.fullmatch('[a-f0-9]{32}', str(clip.get('task_id', ''))):
        raise ValueError('Identificador do trecho inválido.')
    if not clip.get('source_url') or not clip.get('video_id'):
        raise ValueError('Analise o vídeo antes de selecionar o trecho.')
    a,b,d = (clip.get(k) for k in ('start','end','source_duration'))
    if any(type(x) not in (float,int) or not math.isfinite(x) for x in (a,b,d)) or not 0 <= a < b <= d:
        raise ValueError('O trecho deve começar antes do fim e estar dentro da duração conhecida.')
    return clip


def create(url, video_id, duration, start, end):
    return validate(dict(schema=1, task_id=uuid.uuid4().hex, source_url=url, video_id=str(video_id or ''),
                         source_duration=duration, start=seconds(start), end=seconds(end)))


def repeat(job):
    result = copy.deepcopy(job)
    if result.get('clip'):
        result['clip']['task_id'] = uuid.uuid4().hex
    return result


def label(clip):
    return f'{timestamp(clip["start"])}–{timestamp(clip["end"])}'


def snapshot(job):
    return {k:copy.deepcopy(job.get(k)) for k in ('url','clip','kind','container','height','selected_height','audio_language','destination')}


def file_sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def fingerprint(job):
    return hashlib.sha256(json.dumps(snapshot(job),sort_keys=True).encode()).hexdigest()


class Workspace:
    def __init__(self, job, root):
        self.job=job;self.clip=validate(job['clip']);self.root=Path(root).resolve()
        if job['url'] != self.clip['source_url']:
            raise ValueError('O endereço da tarefa difere do trecho analisado.')
        for component in ('partial-downloads','download-temporary','download-temporary/partial'):
            p=self.root/component
            if p.is_symlink():raise ValueError('Diretório temporário inseguro.')
            p.mkdir(parents=True,exist_ok=True)
        self.identity=self.clip['task_id'];self.digest=fingerprint(job)
        self.path=self.root/'download-temporary/partial'/self.identity
        self.record=self.root/'partial-downloads'/(self.identity+'.json')
        self.lock=self.record.with_suffix('.lock')
        self.marker=self.path/'.owner.json'
        self.owner=dict(owner='horizon-partial-v1',task_id=self.identity,fingerprint=self.digest)

    def __enter__(self):
        if self.record.exists():
            old=json.loads(self.record.read_text())
            if any(old.get(k)!=v for k,v in self.owner.items()):raise ValueError('Identificador já usado com outras preferências.')
        if self.record.is_symlink() or self.lock.is_symlink():raise ValueError('Registro temporário inseguro.')
        if self.lock.exists():
            previous=json.loads(self.lock.read_text())
            if previous.get('fingerprint')!=self.digest:raise ValueError('Bloqueio de outra tarefa.')
            try:os.kill(previous['pid'],0)
            except ProcessLookupError:self.lock.unlink()
            else:raise ValueError('Este trecho já está em execução.')
        with self.lock.open('x') as f:json.dump(dict(self.owner,pid=os.getpid()),f)
        try:
            if self.path.is_symlink():raise ValueError('Diretório temporário inseguro.')
            if self.path.exists():self.check_owner()
            else:
                self.path.mkdir()
                self.marker.write_text(json.dumps(self.owner))
            self.save('running')
            return self
        except BaseException:
            self.lock.unlink(missing_ok=True);raise

    def check_owner(self):
        if self.path.is_symlink() or self.path.resolve().parent != self.root/'download-temporary/partial':
            raise ValueError('Diretório temporário inseguro.')
        if not self.marker.is_file() or json.loads(self.marker.read_text())!=self.owner:
            raise ValueError('Temporários sem identificação: preservados.')

    def save(self,state,**extra):
        previous=json.loads(self.record.read_text()) if self.record.is_file() else {}
        data=dict(previous,**self.owner,state=state,preferences=snapshot(self.job),**extra)
        temporary=self.record.with_suffix('.'+uuid.uuid4().hex+'.tmp')
        with temporary.open('x') as f:
            json.dump(data,f);f.flush();os.fsync(f.fileno())
        os.replace(temporary,self.record)

    def publish(self,path):
        path=Path(path).resolve()
        if path.parent!=self.path:raise ValueError('Saída fora da pasta da tarefa.')
        destination=Path(self.job['destination']).resolve();destination.mkdir(parents=True,exist_ok=True)
        target=destination/path.name
        if self.record.is_file():
            receipt=json.loads(self.record.read_text())
            if receipt.get('output')==str(target) and target.is_file() and not target.is_symlink():
                if file_sha(target)==receipt.get('output_sha256'):return str(target)
                raise ValueError('A saída publicada foi modificada; preservada sem sobrescrita.')
        # Link a verified complete inode atomically; never expose an incomplete final output.
        import errno
        digest=file_sha(path)
        try:os.link(path,target)
        except OSError as exc:
            if exc.errno!=errno.EXDEV:raise
            pending=destination/('.horizon-'+self.identity+'.pending')
            try:
                with pending.open('xb') as out:
                    st=os.fstat(out.fileno())
                    self.save('publishing',pending=str(pending),pending_inode=st.st_ino,pending_device=st.st_dev)
                    with path.open('rb') as inp:shutil.copyfileobj(inp,out)
                    out.flush();os.fsync(out.fileno())
                os.link(pending,target)
            finally:self.cleanup_pending()
        self.save('published',output=str(target),output_sha256=digest)
        return str(target)

    def cleanup_pending(self):
        if not self.record.is_file():return
        record=json.loads(self.record.read_text())
        if any(record.get(k)!=v for k,v in self.owner.items()):raise ValueError('Registro de outra tarefa: preservado.')
        pending=record.get('pending')
        if not pending:return
        expected=Path(self.job['destination']).resolve()/('.horizon-'+self.identity+'.pending')
        if str(expected)!=pending:raise ValueError('Caminho de publicação inesperado: preservado.')
        if expected.is_symlink():raise ValueError('Publicação substituída: preservada.')
        if expected.exists():
            st=expected.stat()
            if (st.st_ino,st.st_dev)!=(record.get('pending_inode'),record.get('pending_device')):
                raise ValueError('Publicação de outro arquivo: preservada.')
            expected.unlink()

    def __exit__(self,kind,error,tb):
        try:
            self.cleanup_pending();self.check_owner();shutil.rmtree(self.path)
            self.save('failed' if kind else 'completed')
        finally:self.lock.unlink(missing_ok=True)


def cleanup_cancelled(job,root):
    if not job.get('clip'):return
    workspace=Workspace(job,root)
    if workspace.lock.exists():
        previous=json.loads(workspace.lock.read_text())
        try:os.kill(previous['pid'],0)
        except ProcessLookupError:pass
        else:raise ValueError('O processo da tarefa ainda está ativo.')
    workspace.cleanup_pending()
    if workspace.path.exists():
        workspace.check_owner();shutil.rmtree(workspace.path)
    workspace.save('cancelled');workspace.lock.unlink(missing_ok=True)


def configure(ydl,job):
    from yt_dlp.utils import download_range_func
    from yt_dlp.postprocessor import PostProcessor
    from yt_dlp.downloader import get_suitable_downloader
    from yt_dlp.downloader.external import FFmpegFD
    clip=validate(job['clip'])
    class ClipGuardPP(PostProcessor):  # yt-dlp names it 'ClipGuard' (worker.py marks the cut with it)
        def run(self,info):
            duration=info.get('duration')
            if str(info.get('id'))!=clip['video_id'] or not duration or duration<clip['end'] or info.get('is_live'):
                raise ValueError('O vídeo ou a duração mudou. Analise novamente antes de baixar o trecho.')
            if info.get('section_start')!=clip['start'] or info.get('section_end')!=clip['end']:
                raise ValueError('O motor não confirmou o intervalo. Download integral bloqueado.')
            downloader=get_suitable_downloader(info,self._downloader.params)
            if not downloader or not issubclass(downloader,FFmpegFD) or not FFmpegFD.can_download(info):
                raise ValueError('Esta fonte não permite transporte parcial com FFmpeg. Sem fallback integral.')
            if info.get('dynamic_range') not in (None,'SDR'):
                raise ValueError('Trechos HDR ainda não foram validados nesta candidata.')
            if job['kind']=='audio':
                codec={'webm':'libopus','opus':'libopus','ogg':'libvorbis','mp3':'libmp3lame','flac':'flac','wav':'pcm_s16le'}.get(info.get('ext'),'aac')
                info.setdefault('downloader_options',{})['ffmpeg_args_out']=['-c:a',codec]
            return [],info
    video=job['kind']=='video'
    output_args=(['-c:v','libx264','-preset','fast','-crf','18','-c:a','aac','-b:a','192k'] if video else ['-vn'])
    ydl.params.update(download_ranges=download_range_func(None,[(clip['start'],clip['end'])]),
                      external_downloader='ffmpeg',force_keyframes_at_cuts=True,
                      external_downloader_args={'ffmpeg_o':output_args})
    ydl.add_post_processor(ClipGuardPP(ydl),when='before_dl')


def verify_interval(verification,clip):
    measured=float(verification.get('duration') or 0);expected=clip['end']-clip['start']
    if abs(measured-expected)>0.15 or (verification.get('start_delta_seconds') or 0)>0.15:
        raise ValueError(f'O arquivo não respeitou a duração/sincronismo do trecho; não será publicado. Esperado={expected:.6f}s; medido={measured:.6f}s; diferença A/V={verification.get("start_delta_seconds")}.')
    verification.update(interval_requested=label(clip),interval_duration_seconds=expected,
                        duration_error_seconds=measured-expected,precision='Corte com recodificação para precisão; tolerância temporal 150 ms.')

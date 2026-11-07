"""Clip from a transcript selection: time helpers, source detection and the local
FFmpeg cut worker. Reuses the download engine's encoding and verification."""
import json
import math
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

# Same encoding as the partial download engine (app/partial_download.configure).
VIDEO_ARGS = ['-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-c:a', 'aac', '-b:a', '192k']
AUDIO_ARGS = ['-vn', '-c:a', 'aac', '-b:a', '192k']
TOLERANCE = 0.15  # seconds, same as verify_interval


def parse_clock(text):
    """HH:MM:SS(.mmm), MM:SS(.mmm) or SS(.mmm) -> seconds."""
    value = str(text).strip()
    if not re.fullmatch(r'\d+(?::\d{1,2}){0,2}(?:[.,]\d{1,3})?', value):
        raise ValueError('Use HH:MM:SS.mmm, MM:SS ou segundos.')
    value = value.replace(',', '.')
    fraction = 0.0
    if '.' in value:
        value, decimals = value.split('.')
        fraction = int(decimals.ljust(3, '0')[:3]) / 1000
    parts = [int(x) for x in value.split(':')]
    if len(parts) > 1 and parts[-1] >= 60 or len(parts) == 3 and parts[1] >= 60:
        raise ValueError('Minutos/segundos inválidos.')
    total = 0
    for part in parts: total = total * 60 + part
    return total + fraction


def format_clock(seconds):
    seconds = max(0.0, float(seconds)); millis = int(round(seconds * 1000))
    return f'{millis // 3600000:02}:{millis // 60000 % 60:02}:{millis // 1000 % 60:02}.{millis % 1000:03}'


def file_label(seconds):
    return format_clock(seconds).replace(':', '-').replace('.', ',')


def source_of(project):
    """('url', url) for online transcripts, ('local', Path) for files, (None, reason)."""
    source = (project or {}).get('source') or {}
    if source.get('url'):
        return 'url', source['url']
    original = source.get('original_file') or (source.get('file') if source.get('kind') == 'local' else None)
    if not original:
        return None, 'A origem desta transcrição não está disponível.'
    path = Path(original)
    if not path.is_file():
        return None, 'O arquivo original foi movido ou excluído.'
    identity = source.get('original_identity') or {}
    if identity:
        stat = path.stat()
        if stat.st_size != identity.get('bytes') or stat.st_mtime_ns != identity.get('mtime_ns'):
            return None, 'O arquivo original foi alterado depois da transcrição.'
    return 'local', path


def check_interval(start, end, duration=None):
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (start, end)):
        raise ValueError('Intervalo inválido.')
    if start < 0 or end <= start:
        raise ValueError('O início deve ser antes do fim.')
    if end - start < 0.2:
        raise ValueError('O trecho é curto demais.')
    if duration and end > duration + 0.05:
        raise ValueError('O fim passa da duração da mídia.')


def download_record(url, start, end):
    """Record understood by PartialControls.restore (whole seconds, never cutting speech:
    start rounds down, end rounds up)."""
    clip = dict(start=int(math.floor(start)), end=int(math.ceil(end)))
    return dict(source_url=url, partial_json=json.dumps(dict(clip=clip)))


def output_path(directory, stem, start, end, suffix):
    directory = Path(directory)
    safe = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', ' ', stem).strip().strip('.') or 'corte'
    base = f'{safe[:120]} [{file_label(start)} – {file_label(end)}]'
    candidate = directory / f'{base}{suffix}'; n = 2
    while candidate.exists():
        candidate = directory / f'{base} ({n}){suffix}'; n += 1
    return candidate


def emit(event, **values):
    sys.stdout.write(json.dumps({'event': event, **values}, ensure_ascii=True) + '\n'); sys.stdout.flush()


def probe(ffprobe, path):
    result = subprocess.run([ffprobe, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)],
                            capture_output=True, text=True, timeout=60)
    if result.returncode: raise RuntimeError('Não foi possível ler o arquivo original: ' + result.stderr[-500:])
    data = json.loads(result.stdout); streams = data.get('streams', [])
    video = [s for s in streams if s.get('codec_type') == 'video' and not s.get('disposition', {}).get('attached_pic')]
    audio = [s for s in streams if s.get('codec_type') == 'audio']
    return dict(video=video[0] if video else None, audio=bool(audio), duration=float(data.get('format', {}).get('duration') or 0))


def cut(job, emit=emit, should_stop=lambda: False):
    """Cut [start,end) of a local file into a NEW file next to `destination`.
    Never writes to the original; publishes only a verified file, without overwriting."""
    from .paths import media_tools
    from .verification import verify
    ffmpeg, ffprobe = media_tools()
    source = Path(job['source']); start = float(job['start']); end = float(job['end'])
    if not source.is_file(): raise RuntimeError('O arquivo original não foi encontrado.')
    info = probe(ffprobe, source)
    check_interval(start, end, info['duration'] or None)
    if not info['video'] and not info['audio']: raise RuntimeError('O arquivo não tem áudio nem vídeo.')
    destination = Path(job['destination']); destination.mkdir(parents=True, exist_ok=True)
    suffix = '.mp4' if info['video'] else '.m4a'
    final = output_path(destination, source.stem, start, end, suffix)
    temporary = destination / f'.horizonte-corte-{job["id"]}.part{suffix}'
    from .catalog import resolution
    source_p = resolution((info['video'] or {}).get('width'), (info['video'] or {}).get('height'))
    emit('cut_started', output=str(final), temporary=str(temporary),
         height=source_p, width=(info['video'] or {}).get('width'))
    duration = end - start
    # Input seeking + re-encode: frame-accurate in current FFmpeg; resolution unchanged (no scaling).
    args = [ffmpeg, '-nostdin', '-hide_banner', '-v', 'error', '-progress', 'pipe:1', '-nostats', '-y',
            '-ss', f'{start:.3f}', '-i', str(source), '-t', f'{duration:.3f}',
            '-map', '0:v:0?', '-map', '0:a:0?', '-sn', '-dn', '-map_metadata', '0',
            *(VIDEO_ARGS if info['video'] else AUDIO_ARGS), '-movflags', '+faststart', str(temporary)]
    # r5: stderr goes to a file, so a flood of decoder errors can never fill the
    # pipe and stall FFmpeg while we read progress from stdout.
    import tempfile
    log = Path(tempfile.gettempdir()) / f'horizonte-corte-{job["id"]}.log'  # never in the user's folder
    errors = log.open('w+', encoding='utf-8', errors='replace')
    process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=errors, text=True)
    try:
        for line in process.stdout:
            if should_stop(): process.kill(); raise InterruptedError('Corte cancelado.')
            key, _, value = line.strip().partition('=')
            if key in ('out_time_us', 'out_time_ms') and value.isdigit():
                emit('cut_progress', percent=min(99.0, int(value) / 1e6 / duration * 100))
        code = process.wait(); errors.flush(); errors.seek(0); error = errors.read()[-1500:]
        if code: raise RuntimeError('O FFmpeg não conseguiu gerar o corte: ' + error)
        emit('cut_stage', message='Verificando o corte…')
        result = verify(temporary, ffmpeg, ffprobe, bool(info['video']), info['audio'])
        measured = float(result.get('duration') or 0)
        if abs(measured - duration) > TOLERANCE or (result.get('start_delta_seconds') or 0) > TOLERANCE:
            raise RuntimeError(f'O corte não respeitou a duração/sincronismo (esperado {duration:.3f}s, medido {measured:.3f}s).')
        if info['video'] and result.get('height') != source_p:   # both in "p" (short side)
            raise RuntimeError('A resolução do corte difere da original.')
        if final.exists(): final = output_path(destination, source.stem, start, end, suffix)
        final = publish(temporary, final, lambda: output_path(destination, source.stem, start, end, suffix))
        emit('cut_complete', path=str(final), duration=measured, height=result.get('height'), verification=result)
        return final
    finally:
        if process.poll() is None:
            process.kill(); process.wait()
        errors.close(); log.unlink(missing_ok=True)
        temporary.unlink(missing_ok=True)


def publish(temporary, final, next_name):
    """Expose a verified file under `final` without ever overwriting another file.

    Hard links are atomic and refuse existing names, but exFAT/FAT drives and many
    network shares do not support them (EPERM/ENOTSUP). Then fall back to an
    exclusive rename: the name is re-checked right before the rename and the
    hidden temporary name is unique per job, so nothing existing is replaced."""
    import errno
    try:
        os.link(temporary, final)
        temporary.unlink(missing_ok=True)
        return final
    except FileExistsError:
        return publish(temporary, next_name(), next_name)
    except OSError as exc:
        if exc.errno not in (errno.EPERM, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EMLINK, errno.EXDEV, errno.ENOSYS, errno.EACCES):
            raise
    for _ in range(100):
        if not final.exists() and not final.is_symlink():
            os.rename(temporary, final)
            return final
        final = next_name()
    raise RuntimeError('Não foi possível escolher um nome livre para o corte.')


def main(job_path):
    try:
        if os.name != 'nt': os.setsid()  # one process group: worker + FFmpeg, killed together on cancel
        job = json.loads(Path(job_path).read_text(encoding='utf-8'))
        cut(job)
        return 0
    except InterruptedError as exc:
        emit('cut_cancelled', message=str(exc)); return 2
    except Exception as exc:
        emit('cut_error', message=str(exc)); return 1


def new_job(source, start, end, destination):
    return dict(id=uuid.uuid4().hex, source=str(source), start=float(start), end=float(end),
                destination=str(destination), created=time.time())
